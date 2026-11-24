from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import Response
from app.report_service import generate_compliance_pdf
from sqlalchemy.orm import Session
from sqlalchemy import or_
import jwt
from app.document_processing import extract_contract_text
from app.encryption_service import encrypt_json, read_stored_json, encrypt_file_bytes
from app.document_processing import extract_pdf_text, extract_docx_text
from pathlib import Path
import uuid
import io
import zipfile
from docx import Document
from app.llm_service import extract_contract_clauses
from app.database import engine, SessionLocal
from app.models import Base, User, Contract, AuditLog, ContractAnalysis
from app.schemas import UserCreate, UserLogin, ContractCreate
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)
from app.rule_engine import (
    evaluate_contract,
    apply_verification_status,
)


app = FastAPI()
bearer_scheme = HTTPBearer()

Base.metadata.create_all(bind=engine)


# Create a database session for each request
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def log_action(
    db: Session,
    user_id: int,
    action: str,
    contract_id: int | None = None
):
    # Create a new audit log record
    audit_log = AuditLog(
        user_id=user_id,
        contract_id=contract_id,
        action=action
    )

    # Add the record to the current database session
    db.add(audit_log)




@app.get("/")
def home():
    return {"message": "AI Contract Compliance Checker API is running"}


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db)
):
    # Extract JWT token from Authorization header
    token = credentials.credentials

    # Define authentication error
    credentials_exception = HTTPException(
        status_code=401,
        detail="Invalid or expired token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    # Verify and decode JWT
    try:
        payload = decode_access_token(token)
        user_id = payload.get("sub")

        if user_id is None:
            raise credentials_exception

        user_id = int(user_id)

    except (jwt.PyJWTError, ValueError, TypeError):
        raise credentials_exception

    # Find user in database
    current_user = db.query(User).filter(
        User.id == user_id
    ).first()

    if current_user is None:
        raise credentials_exception

    return current_user

def require_admin(
    current_user: User = Depends(get_current_user)
):
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )

    return current_user




@app.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(user: UserCreate, db: Session = Depends(get_db)):

    # Check if username or email already exists
    existing_user = db.query(User).filter(
        or_(
            User.username == user.username,
            User.email == user.email
        )
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="Username or email already registered"
        )

    # bcrypt accepts passwords up to 72 bytes
    if len(user.password.encode("utf-8")) > 72:
        raise HTTPException(
            status_code=400,
            detail="Password must not exceed 72 bytes"
        )

    # Hash the password
    hashed_password = hash_password(user.password)

    # Create a new user
    new_user = User(
        username=user.username,
        email=user.email,
        password_hash=hashed_password
    )

    # Save user to PostgreSQL
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User registered successfully",
        "user_id": new_user.id,
        "username": new_user.username
    }



@app.post("/login")
def login_user(user: UserLogin, db: Session = Depends(get_db)):

    # Find user by email
    existing_user = db.query(User).filter(
        User.email == user.email
    ).first()

    # Check if user exists
    if not existing_user:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    # Verify password
    if not verify_password(
        user.password,
        existing_user.password_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )
        # Generate JWT access token
    access_token = create_access_token(existing_user.id)

    return {
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "bearer"
    }
 
@app.get("/users/me")
def read_current_user(
    current_user: User = Depends(get_current_user)
):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "email": current_user.email,
        "role": current_user.role
    }



@app.post("/contracts", status_code=status.HTTP_201_CREATED)
def create_contract(
    contract: ContractCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    
    # Create contract record
    new_contract = Contract(
        title=contract.title,
        filename=contract.filename,
        status="pending_upload",
        user_id=current_user.id
    )

       
        # Save contract and generate its ID
    db.add(new_contract)
    db.flush()

    # Record the contract creation event
    log_action(
        db=db,
        user_id=current_user.id,
        action="CONTRACT_CREATED",
        contract_id=new_contract.id
    )

    # Save contract and audit log together
    db.commit()
    db.refresh(new_contract)

    return {
        "message": "Contract record created successfully",
        "contract_id": new_contract.id,
        "title": new_contract.title,
        "filename": new_contract.filename,
        "status": new_contract.status,
        "user_id": new_contract.user_id
    }


@app.post("/contracts/{contract_id}/upload")
async def upload_contract(
    contract_id: int,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Find the contract belonging to the current user
    contract = db.query(Contract).filter(
        Contract.id == contract_id,
        Contract.user_id == current_user.id
    ).first()

    if contract is None:
        raise HTTPException(
            status_code=404,
            detail="Contract not found"
        )

    # Validate file extension
    original_filename = file.filename or ""
    extension = Path(original_filename).suffix.lower()

    if extension not in {".pdf", ".docx"}:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are allowed"
        )

    # Read at most 10 MB + 1 byte
    max_size = 10 * 1024 * 1024
    content = await file.read(max_size + 1)

    if len(content) > max_size:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds 10 MB"
        )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    # Validate actual file content
    if extension == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Invalid PDF file"
            )

    elif extension == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                required_files = {
                    "[Content_Types].xml",
                    "word/document.xml"
                }

                if not required_files.issubset(
                    set(archive.namelist())
                ):
                    raise ValueError("Invalid DOCX structure")

                # Reject potentially unsafe ZIP entries
                if len(archive.infolist()) > 2000:
                    raise ValueError("Too many DOCX entries")

                total_uncompressed = sum(
                    item.file_size
                    for item in archive.infolist()
                )

                if total_uncompressed > 50 * 1024 * 1024:
                    raise ValueError("DOCX content is too large")

            # Confirm that python-docx can open the document
            Document(io.BytesIO(content))

        except (zipfile.BadZipFile, ValueError, Exception):
            raise HTTPException(
                status_code=400,
                detail="Invalid or unsupported DOCX file"
            )

    # Create upload directory
    upload_dir = (
        Path(__file__).resolve().parent.parent / "uploads"
    )
    upload_dir.mkdir(parents=True, exist_ok=True)

    # Generate a unique and safe filename
    unique_filename = f"{uuid.uuid4().hex}{extension}"
    

    # Encrypt the validated contract before saving it
    try:
        encrypted_content = encrypt_file_bytes(content)

    # Save encrypted files with a distinct extension
        encrypted_filename = f"{unique_filename}.enc"
        encrypted_file_path = upload_dir / encrypted_filename

        encrypted_file_path.write_bytes(encrypted_content)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to encrypt and save contract"
        )

    # Store the encrypted filename in the database
    unique_filename = encrypted_filename

        # Remember the previous file before updating the contract
    previous_filename = contract.filename

    # Update contract record
    contract.filename = unique_filename
    contract.status = "uploaded"

    

    # Record the contract upload event
    log_action(
        db=db,
        user_id=current_user.id,
        action="CONTRACT_UPLOADED",
        contract_id=contract.id
    )


        # Save contract update and audit log together
    try:
        db.commit()

    except Exception:
        db.rollback()

        # Delete the encrypted file if saving to DB fails
        encrypted_file_path.unlink(missing_ok=True)

        raise HTTPException(
            status_code=500,
            detail="Unable to complete contract upload"
        )
     # Delete the previous uploaded file after a successful commit
    if previous_filename and previous_filename != unique_filename:
        previous_file_path = upload_dir / Path(previous_filename).name

        try:
            previous_file_path.unlink(missing_ok=True)
        except OSError:
            # The new upload succeeded; old-file cleanup can be retried
            pass
# Return upload result
    return {
        "message": "Contract uploaded successfully",
        "contract_id": contract.id,
        "filename": unique_filename,
        "file_type": extension,
        "status": contract.status
    }
  

@app.get("/contracts/{contract_id}/extract-text")
def extract_contract_text_endpoint(
    contract_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Find the contract belonging to the current user
    contract = db.query(Contract).filter(
        Contract.id == contract_id,
        Contract.user_id == current_user.id
    ).first()

    if contract is None:
        raise HTTPException(
            status_code=404,
            detail="Contract not found"
        )

    if contract.status != "uploaded":
        raise HTTPException(
            status_code=400,
            detail="Contract has not been uploaded yet"
        )

    # Locate the uploaded contract
    upload_dir = Path(__file__).resolve().parent.parent / "uploads"
    file_path = upload_dir / contract.filename

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Uploaded contract file not found"
        )

    # Extract text from encrypted or legacy contract files
    try:
        extracted_text = extract_contract_text(file_path)

    except Exception as exc:
        raise HTTPException(
            status_code=422,
            detail="Unable to extract text from contract"
        ) from exc

    # Return extraction result
    return {
        "contract_id": contract.id,
        "filename": contract.filename,
        "extracted_text": extracted_text,
        "character_count": len(extracted_text)
    }


@app.get("/contracts/{contract_id}/analyze")
def analyze_contract(
    contract_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Find the contract belonging to the current user
    contract = db.query(Contract).filter(
        Contract.id == contract_id,
        Contract.user_id == current_user.id
    ).first()

    if contract is None:
        raise HTTPException(
            status_code=404,
            detail="Contract not found"
        )

    if contract.status != "uploaded":
        raise HTTPException(
            status_code=400,
            detail="Contract must be uploaded before analysis"
        )

    # Locate the uploaded contract
    upload_dir = Path(__file__).resolve().parent.parent / "uploads"
    file_path = upload_dir / contract.filename

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Uploaded contract file not found"
        )

        # Extract text from encrypted or legacy contract files
    try:
        extracted_text = extract_contract_text(file_path)

    except Exception as exc:
        print(
            f"Contract extraction failed: "
            f"{type(exc).__name__}: {exc}"
        )

        raise HTTPException(
            status_code=422,
            detail="Unable to extract text from contract"
        ) from exc
    

    # Extract clauses using OpenAI
    try:
        extraction_result = extract_contract_clauses(extracted_text)

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="AI clause extraction failed"
        )

    clauses = extraction_result["clauses"]
    verification = extraction_result["verification"]

        # Evaluate clauses using the deterministic rule engine
    evaluation = evaluate_contract(clauses)

    # Adjust findings based on AI extraction verification
    evaluation = apply_verification_status(
        evaluation,
        verification
    )

    # Use the final risk after verification adjustments
    overall_risk = evaluation["overall_risk"]


    # Encrypt sensitive data before storing it
    try:
        encrypted_clauses = encrypt_json(clauses)
        encrypted_findings = encrypt_json(evaluation["findings"])

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to encrypt contract analysis"
        )

    # Save encrypted analysis results to PostgreSQL
    analysis = ContractAnalysis(
        contract_id=contract.id,
        clauses=encrypted_clauses,
        verification=verification,
        overall_risk=overall_risk,
        findings=encrypted_findings
    )

    try:
        db.add(analysis)

        # Flush to generate analysis ID before committing
        db.flush()

        # Record the analysis event in the audit log
        log_action(
            db=db,
            user_id=current_user.id,
            action="CONTRACT_ANALYZED",
            contract_id=contract.id
        )

        # Save analysis and audit log together
        db.commit()

        db.refresh(analysis)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to save contract analysis"
        )

    return {
        "analysis_id": analysis.id,
        "contract_id": contract.id,
        "title": contract.title,
        "clauses": clauses,
        "verification": verification,
        "overall_risk": overall_risk,
        "findings": evaluation["findings"],
        "analyzed_at": analysis.analyzed_at
    }



@app.get("/contracts/{contract_id}/analyses")
def get_contract_analyses(
    contract_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Verify contract ownership
    contract = db.query(Contract).filter(
        Contract.id == contract_id,
        Contract.user_id == current_user.id
    ).first()

    if contract is None:
        raise HTTPException(
            status_code=404,
            detail="Contract not found"
        )

    # Retrieve saved analyses, newest first
    analyses = db.query(ContractAnalysis).filter(
        ContractAnalysis.contract_id == contract_id
    ).order_by(
        ContractAnalysis.analyzed_at.desc(),
        ContractAnalysis.id.desc()
    ).all()

    # Decrypt new analyses while supporting legacy JSON
    analysis_results = []

    try:
        for analysis in analyses:
            clauses = read_stored_json(analysis.clauses)
            findings = read_stored_json(analysis.findings)

            analysis_results.append({
                "analysis_id": analysis.id,
                "overall_risk": analysis.overall_risk,
                "clauses": clauses,
                "verification": analysis.verification,
                "findings": findings,
                "analyzed_at": analysis.analyzed_at
            })

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to read contract analyses"
        )

    return {
        "contract_id": contract.id,
        "title": contract.title,
        "total_analyses": len(analyses),
        "analyses": analysis_results
    }


@app.get("/analyses/{analysis_id}")
def get_analysis_by_id(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Retrieve analysis and verify contract ownership
    result = (
        db.query(ContractAnalysis, Contract)
        .join(
            Contract,
            ContractAnalysis.contract_id == Contract.id
        )
        .filter(
            ContractAnalysis.id == analysis_id,
            Contract.user_id == current_user.id
        )
        .first()
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found"
        )

    analysis, contract = result

    # Read legacy JSON or decrypt encrypted JSON
    try:
        clauses = read_stored_json(analysis.clauses)
        findings = read_stored_json(analysis.findings)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to read contract analysis"
        )

    return {
        "analysis_id": analysis.id,
        "contract_id": contract.id,
        "title": contract.title,
        "clauses": clauses,
        "verification": analysis.verification,
        "overall_risk": analysis.overall_risk,
        "findings": findings,
        "analyzed_at": analysis.analyzed_at
    }

@app.get("/contracts")
def get_my_contracts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    contracts = (
        db.query(Contract)
        .filter(Contract.user_id == current_user.id)
        .order_by(Contract.id.desc())
        .all()
    )

    return {
        "total_contracts": len(contracts),
        "contracts": [
            {
                "contract_id": contract.id,
                "title": contract.title,
                "filename": contract.filename,
                "status": contract.status,
                "uploaded_at": contract.uploaded_at
            }
            for contract in contracts
        ]
    }

@app.get("/analytics/summary")
def get_analytics_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Retrieve contracts owned by the current user
    contracts = db.query(Contract).filter(
        Contract.user_id == current_user.id
    ).all()

    contract_ids = [contract.id for contract in contracts]

    if not contract_ids:
        return {
            "total_contracts": 0,
            "total_analyses": 0,
            "risk_distribution": {
                "High": 0,
                "Medium": 0,
                "Low": 0
            }
        }

    # Retrieve saved analyses for the user's contracts
    analyses = db.query(ContractAnalysis).filter(
        ContractAnalysis.contract_id.in_(contract_ids)
    ).all()

    risk_distribution = {
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    for analysis in analyses:
        if analysis.overall_risk in risk_distribution:
            risk_distribution[analysis.overall_risk] += 1

    return {
        "total_contracts": len(contracts),
        "total_analyses": len(analyses),
        "risk_distribution": risk_distribution
    }

@app.get("/reports/{analysis_id}")
def get_contract_compliance_report(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # Retrieve analysis and verify contract ownership
    result = (
        db.query(ContractAnalysis, Contract)
        .join(
            Contract,
            ContractAnalysis.contract_id == Contract.id
        )
        .filter(
            ContractAnalysis.id == analysis_id,
            Contract.user_id == current_user.id
        )
        .first()
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found"
        )

    analysis, contract = result

    # Read legacy JSON or decrypt Fernet-encrypted data
    try:
        clauses = read_stored_json(analysis.clauses)
        findings = read_stored_json(analysis.findings)

        if not isinstance(clauses, dict):
            raise ValueError("Invalid clauses format")

        if not isinstance(findings, list):
            raise ValueError("Invalid findings format")

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to read contract analysis"
        )

    # Calculate finding statistics using decrypted data
    risk_summary = {
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    for finding in findings:
        risk = finding.get("risk")

        if risk in risk_summary:
            risk_summary[risk] += 1

        # Record report access in audit logs
    log_action(
        db,
        current_user.id,
        "REPORT_VIEWED",
        contract.id
    )
    db.commit()

    return {
        "report_title": "Contract Compliance Report",
        "analysis_id": analysis.id,
        "contract": {
            "contract_id": contract.id,
            "title": contract.title,
            "filename": contract.filename
        },
        "analyzed_at": analysis.analyzed_at,
        "overall_risk": analysis.overall_risk,
        "risk_summary": risk_summary,
        "clauses": clauses,
        "verification": analysis.verification,
        "findings": findings,
        
    }

@app.get("/reports/{analysis_id}/pdf")
def download_contract_compliance_pdf(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)

):
    # Retrieve analysis and verify contract ownership
    result = (
        db.query(ContractAnalysis, Contract)
        .join(
            Contract,
            ContractAnalysis.contract_id == Contract.id
        )
        .filter(
            ContractAnalysis.id == analysis_id,
            Contract.user_id == current_user.id
        )
        .first()
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Analysis not found"
        )

    analysis, contract = result

    # Read legacy JSON or decrypt Fernet-encrypted data
    try:
        clauses = read_stored_json(analysis.clauses)
        findings = read_stored_json(analysis.findings)

        if not isinstance(clauses, dict):
            raise ValueError("Invalid clauses format")

        if not isinstance(findings, list):
            raise ValueError("Invalid findings format")

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to read contract analysis"
        )

    # Calculate risk statistics using decrypted findings
    risk_summary = {
        "High": 0,
        "Medium": 0,
        "Low": 0
    }

    for finding in findings:
        risk = finding.get("risk")

        if risk in risk_summary:
            risk_summary[risk] += 1

    # Prepare report data
    report_data = {
        "analysis_id": analysis.id,
        "contract": {
            "contract_id": contract.id,
            "title": contract.title,
            "filename": contract.filename
        },
        "analyzed_at": analysis.analyzed_at,
        "overall_risk": analysis.overall_risk,
        "risk_summary": risk_summary,
        "clauses": clauses,
        "verification": analysis.verification,
        "findings": findings,
        "disclaimer": (
            "This report provides automated contract risk screening "
            "and does not constitute legal advice."
        )
    }

    # Generate PDF
    try:
        pdf_content = generate_compliance_pdf(report_data)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to generate PDF report"
        )

    # Record PDF report download in audit logs
    log_action(
        db,
        current_user.id,
        "REPORT_DOWNLOADED",
        contract.id
    )
    db.commit()

    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="contract_report_{analysis.id}.pdf"'
            )
        }
    )

@app.get("/admin/audit-logs")
def get_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    # Record administrative access
    log_action(
        db,
        current_user.id,
        "AUDIT_LOGS_VIEWED"
    )
    db.commit()

    logs = db.query(AuditLog).order_by(
        AuditLog.timestamp.desc()
    ).limit(100).all()

    return [
        {
            "id": log.id,
            "user_id": log.user_id,
            "contract_id": log.contract_id,
            "action": log.action,
            "timestamp": log.timestamp
        }
        for log in logs
    ]

@app.get("/admin/users")
def get_admin_users(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    # Retrieve registered users
    users = db.query(User).order_by(User.id).all()

    # Record administrative access
    log_action(
        db,
        current_user.id,
        "USER_LIST_VIEWED"
    )
    db.commit()

    return [
        {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "role": user.role
        }
        for user in users
    ]

@app.get("/admin/contracts")
def get_admin_contracts(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin)
):
    # Retrieve contract metadata
    contracts = db.query(Contract).order_by(
        Contract.id.desc()
    ).all()

    # Record administrative access
    log_action(
        db,
        current_user.id,
        "CONTRACT_METADATA_VIEWED"
    )
    db.commit()

    return [
        {
            "contract_id": contract.id,
            "title": contract.title,
            "status": contract.status,
            "user_id": contract.user_id,
            "uploaded_at": contract.uploaded_at
        }
        for contract in contracts
    ]






   

   
