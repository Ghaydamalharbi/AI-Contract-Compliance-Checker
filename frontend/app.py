"""Streamlit sign-in for the AI Contract Compliance Checker."""
from base64 import b64encode
from pathlib import Path
import os
import re

import requests
import streamlit as st

st.set_page_config(
    page_title="AI Contract Compliance Checker",
    page_icon="📄",
    layout="wide",
)

st.markdown(
    """
    <style>
    .stApp, [data-testid="stHeader"] { background: #faf3e8; color: #102d24; }
    .block-container { max-width: 92rem; padding: 2.25rem 2rem 2rem; }
    .brand { display: flex; gap: .7rem; align-items: center; color: #102d24;
             font-size: clamp(1rem, 2vw, 1.45rem); font-weight: 700; }
    .brand-icon { position: relative; display: grid; place-items: center;
                  width: 1.85rem; height: 2.15rem; border: 2px solid currentColor;
                  border-radius: .3rem; flex: none; }
    .brand-icon::after { content: ""; position: absolute; top: 0; right: 0;
                        width: .5rem; height: .5rem; border-left: 2px solid;
                        border-bottom: 2px solid; }
    .st-key-auth_layout { max-width: 72rem; margin: clamp(1rem, 5vh, 3rem) auto 0; }
    .st-key-auth_card {
        max-width: 30rem; margin-inline: auto; padding: clamp(1.15rem, 3vw, 2rem);
        background: #fffaf2; border: 1px solid #ded6c9; border-radius: 1rem;
    }
    .st-key-auth_card [data-testid="stForm"] { margin: 0; padding: 0; }
    .st-key-auth_card h1 {
        font-family: Georgia, serif; font-weight: 500; color: #102d24;
        font-size: clamp(2rem, 4vw, 3rem); line-height: 1.1;
    }
    .st-key-auth_switch button { color: #174936; text-decoration: underline; }
    .st-key-contract_workspace { width: 100%; max-width: 62rem; margin-inline: auto; }
    .workspace-banner {
        background: linear-gradient(110deg, #0c362a, #285342);
        position: relative; isolation: isolate; overflow: hidden;
        border-radius: 1rem; padding: 1.65rem clamp(1.1rem, 3vw, 2rem);
        color: #fffaf2; text-align: center;
    }
    .workspace-banner-art {
        position: absolute; z-index: -1; inset: 0 0 0 auto; width: 42%;
        overflow: hidden; background: #102d24; opacity: .44;
    }
    .workspace-banner-art img {
        position: absolute; width: 193.41%; max-width: none; left: -91.59%;
        top: 50%; transform: translateY(-42%);
    }
    .workspace-banner-art::after {
        content: ""; position: absolute; inset: 0;
        background: linear-gradient(90deg, #123b2e, transparent 60%);
    }
    .workspace-banner h1 { color: inherit; padding: 0; text-align: center; font-size: clamp(1.5rem, 4vw, 2.25rem); }
    .st-key-contract_workspace [data-testid="stForm"] {
        max-width: none; margin: 0; padding: clamp(1rem, 3vw, 1.65rem);
        background: #fffaf2; border: 1px solid #ded6c9; border-radius: 1rem;
    }
    .st-key-contract_workspace [data-testid="stFileUploaderDropzone"] {
        border: 1px dashed #8b9e8e; border-radius: .65rem;
        background: #f4f6ef; padding: .9rem;
    }
    .st-key-contract_workspace [data-testid="stFormSubmitButton"] {
        margin-top: .25rem;
    }
    [data-testid="stForm"] h1 { font-family: Georgia, serif; font-weight: 500;
                               color: #102d24; font-size: clamp(3rem, 6vw, 5rem);
                               letter-spacing: -.05em; line-height: 1; }
    [data-testid="stForm"] label p { color: #102d24; font-weight: 650; }
    [data-testid="stForm"] [data-baseweb="input"] {
        background: #fffaf2; border: 1px solid #78897d; border-radius: .5rem;
    }
    [data-testid="stForm"] [data-baseweb="input"] input { color: #102d24; }
    [data-testid="stForm"] [data-baseweb="input"]:focus-within {
        outline: 2px solid #50725c; outline-offset: 2px;
    }
    [data-testid="stFormSubmitButton"] button {
        min-height: 3rem; border-radius: .55rem; border: 0; font-weight: 700;
        background: #0c362a; color: #fffaf2;
    }
    [data-testid="stFormSubmitButton"] button:hover {
        background: #174936; color: #fffaf2;
    }
    [data-testid="stFormSubmitButton"] button:focus-visible {
        outline: 2px solid #50725c; outline-offset: 3px;
    }
    .contract-panel {
        overflow: hidden; border-radius: 1.45rem; background: #102d24;
        color: #fffaf2; text-align: center; margin: 0;
    }
    .contract-artwork { position: relative; overflow: hidden; aspect-ratio: 820 / 741; }
    .contract-artwork img {
        position: absolute; max-width: none; width: 193.41%; height: auto;
        left: -91.59%; top: 0; transform: translateY(-2.4%);
    }
    .contract-artwork::after {
        content: ""; position: absolute; inset: auto 0 0; height: 16%;
        background: linear-gradient(transparent, #102d24);
    }
    .contract-panel figcaption { font-family: Georgia, serif;
        font-size: clamp(1.45rem, 3vw, 3rem); padding: .6rem 1rem 2rem; }
    @media (max-width: 767px) {
        .block-container { padding: 2.5rem 1.15rem 2rem; }
        .st-key-auth_layout { margin-top: 0; }
        .contract-panel { margin: 1rem auto 0; max-width: 28rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

api_url = os.environ.get("CONTRACT_API_URL", "http://127.0.0.1:8000").rstrip("/")


def sign_in(email: str, password: str) -> tuple[str, dict]:
    with requests.Session() as client:
        login = client.post(
            f"{api_url}/login",
            json={"email": email, "password": password},
            timeout=8,
            allow_redirects=False,
        )
        if login.status_code == 401:
            raise PermissionError("Invalid email or password.")
        if login.status_code != 200:
            raise ValueError("Login did not return the expected response.")

        token = login.json()["access_token"]
        if not isinstance(token, str) or not token:
            raise ValueError("Login did not return an access token.")

        profile = client.get(
            f"{api_url}/users/me",
            headers={"Authorization": f"Bearer {token}"},
            timeout=8,
            allow_redirects=False,
        )
        if profile.status_code != 200:
            raise ValueError("The profile could not be loaded.")
        user = profile.json()
        if not isinstance(user, dict) or not isinstance(user.get("username"), str):
            raise ValueError("The profile did not return a username.")
        return token, user


def render_contract_upload(token: str) -> None:
    st.subheader("Upload a contract")
    if "uploaded_contract_id" in st.session_state:
        st.success(f"Contract uploaded. ID: {st.session_state['uploaded_contract_id']}.")

    revision = st.session_state.get("upload_form_revision", 0)
    with st.form(f"contract_upload_{revision}", border=True):
        document = st.file_uploader("Contract file", type=["pdf", "docx"])
        title = st.text_input(
            "Contract title (optional)",
            max_chars=255,
            placeholder="Defaults to the file name",
        )
        submitted = st.form_submit_button("Upload contract", type="primary")

    if not submitted:
        return

    if document is None:
        st.error("Choose a PDF or DOCX file.")
        return
    if not document.size or document.size > 10 * 1024 * 1024:
        st.error("Choose a non-empty file no larger than 10 MB.")
        return
    filename = document.name
    if len(filename) > 255:
        st.error("Choose a file with a shorter name.")
        return
    title = title.strip()
    if title and len(title) < 3:
        st.error("Use at least 3 characters for the title, or leave it blank.")
        return
    if not title:
        title = Path(filename).stem.replace("_", " ").strip()
        if len(title) < 3:
            title = filename

    headers = {"Authorization": f"Bearer {token}"}
    pending = st.session_state.get("pending_upload")
    try:
        with st.spinner("Uploading contract…"), requests.Session() as client:
            if pending is None or pending["title"] != title or pending["filename"] != filename:
                created = client.post(
                    f"{api_url}/contracts",
                    json={"title": title, "filename": filename},
                    headers=headers,
                    timeout=10,
                    allow_redirects=False,
                )
                if created.status_code == 401:
                    raise PermissionError
                if created.status_code != 201:
                    st.error("Could not create the contract record. Please try again.")
                    return
                contract_id = created.json()["contract_id"]
                if type(contract_id) is not int or contract_id < 1:
                    raise ValueError("Invalid contract ID")
                pending = {"title": title, "filename": filename, "contract_id": contract_id}
                st.session_state["pending_upload"] = pending

            contract_id = pending["contract_id"]
            uploaded = client.post(
                f"{api_url}/contracts/{contract_id}/upload",
                headers=headers,
                files={"file": (filename, document.getvalue())},
                timeout=(10, 45),
                allow_redirects=False,
            )
            if uploaded.status_code == 401:
                raise PermissionError
            if uploaded.status_code in (400, 413):
                st.error("The file was rejected. Choose a valid PDF or DOCX up to 10 MB.")
                return
            if uploaded.status_code == 404:
                st.session_state.pop("pending_upload", None)
                st.error("The pending contract could not be found. Submit again to create a new record.")
                return
            if uploaded.status_code != 200 or uploaded.json().get("status") != "uploaded":
                st.error("Could not complete the upload. Please try again.")
                return
    except PermissionError:
        clear_session()
        st.session_state["session_expired"] = True
        st.rerun()
    except requests.exceptions.RequestException:
        st.error("Could not reach the upload service. Please try again.")
        return
    except (AttributeError, KeyError, TypeError, ValueError):
        st.error("The upload service returned an unexpected response. Please try again.")
        return

    st.session_state.pop("pending_upload", None)
    st.session_state.pop("contract_analysis", None)
    st.session_state["uploaded_contract_id"] = contract_id
    st.session_state["upload_form_revision"] = revision + 1
    st.rerun()


def render_contract_analysis(token: str) -> None:
    contract_id = st.session_state.get("uploaded_contract_id")
    if contract_id is None:
        return

    st.subheader("Contract analysis")
    analysis = st.session_state.get("contract_analysis")
    if analysis is None and st.button("Analyze contract", type="primary"):
        try:
            with st.spinner("Analyzing contract…"):
                response = requests.get(
                    f"{api_url}/contracts/{contract_id}/analyze",
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=(10, 120),
                    allow_redirects=False,
                )
            if response.status_code == 401:
                clear_session()
                st.session_state["session_expired"] = True
                st.rerun()
            if response.status_code == 422:
                st.error("Could not read text from this contract. Try a document with selectable text.")
                return
            if response.status_code == 502:
                st.error("The clause extraction service is unavailable. You can try again.")
                return
            if response.status_code != 200:
                st.error("Could not analyze the contract. Please try again.")
                return
            analysis = response.json()
            if (
                not isinstance(analysis, dict)
                or type(analysis.get("analysis_id")) is not int
                or analysis.get("contract_id") != contract_id
                or analysis.get("overall_risk") not in ("Low", "Medium", "High")
                or not isinstance(analysis.get("findings"), list)
                or not all(isinstance(item, dict) for item in analysis["findings"])
            ):
                raise ValueError("Invalid analysis response")
            st.session_state["contract_analysis"] = analysis
            st.rerun()
        except requests.exceptions.RequestException:
            st.error("Could not reach the analysis service. Please try again.")
            return
        except (TypeError, ValueError):
            st.error("The analysis service returned an unexpected response.")
            return

    if analysis is None:
        return

    render_analysis_result(analysis, token)


def render_analysis_result(analysis: dict, token: str) -> None:
    analysis_id = analysis["analysis_id"]
    contract_id = analysis.get("contract_id")
    st.text(analysis.get("title", f"Contract {contract_id}"))
    st.metric("Overall risk", analysis["overall_risk"])
    for finding in analysis["findings"]:
        with st.expander(f"{finding.get('clause', 'Clause')} · {finding.get('risk', 'Unknown')}"):
            st.text(finding.get("status") or "")
            st.text(finding.get("reason") or "")
            if finding.get("evidence"):
                st.text(str(finding["evidence"]))

    if st.button("Prepare PDF report", key=f"prepare_pdf_{analysis_id}"):
        response = get_authenticated_data(f"/reports/{analysis_id}/pdf", token)
        if response is not None:
            if response.content.startswith(b"%PDF-"):
                st.session_state["pdf_report"] = (analysis_id, response.content)
            else:
                st.error("The report service did not return a PDF.")
    report = st.session_state.get("pdf_report")
    if report and report[0] == analysis_id:
        st.download_button(
            "Download PDF report",
            data=report[1],
            file_name=f"contract-report-{analysis_id}.pdf",
            mime="application/pdf",
        )


def get_authenticated_data(path: str, token: str) -> requests.Response | None:
    try:
        response = requests.get(
            f"{api_url}{path}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=(10, 30),
            allow_redirects=False,
        )
    except requests.exceptions.RequestException:
        st.error("Could not reach the contract service. Please try again.")
        return None
    if response.status_code == 401:
        clear_session()
        st.session_state["session_expired"] = True
        st.rerun()
    if response.status_code == 403:
        st.error("Your account does not have permission to view this information.")
        return None
    if response.status_code != 200:
        st.error("Could not load the requested information.")
        return None
    return response


def render_contract_history(token: str) -> None:
    st.subheader("Contract history")
    response = get_authenticated_data("/contracts", token)
    if response is None:
        return
    contracts = response.json().get("contracts", [])
    query = st.text_input("Search contract titles").strip().casefold()
    matches = {item["contract_id"]: item for item in contracts if query in item["title"].casefold()}
    if not matches:
        st.info("No contracts found.")
        return
    contract_id = st.selectbox(
        "Choose a contract",
        matches,
        format_func=lambda key: f"{matches[key]['title']} (#{key})",
    )
    response = get_authenticated_data(f"/contracts/{contract_id}/analyses", token)
    if response is None:
        return
    history = response.json()
    analyses = {item["analysis_id"]: item for item in history["analyses"]}
    if not analyses:
        st.info("This contract has no saved analyses.")
        return
    analysis_id = st.selectbox(
        "Choose a saved analysis",
        analyses,
        format_func=lambda key: f"#{key} · {analyses[key]['overall_risk']} risk",
    )
    render_analysis_result(
        {**analyses[analysis_id], "title": history["title"], "contract_id": contract_id},
        token,
    )


def get_admin_records(path: str, token: str, columns: tuple[str, ...]) -> list[dict] | None:
    response = get_authenticated_data(path, token)
    if response is None:
        return None
    try:
        records = response.json()
        if not isinstance(records, list):
            raise ValueError("Expected a list of admin records.")
        return [{column: record[column] for column in columns} for record in records]
    except (KeyError, TypeError, ValueError):
        st.error("The admin service returned an unexpected response.")
        return None


def render_admin_workspace(token: str) -> None:
    sections_with_icons = (
        ("Dashboard", ":material/dashboard:"),
        ("Account management", ":material/manage_accounts:"),
        ("Contract metadata", ":material/description:"),
        ("Audit log", ":material/history:"),
    )
    view = st.session_state.get("admin_view", "Dashboard")
    for column, (label, icon) in zip(st.columns(4), sections_with_icons):
        if column.button(
            label,
            icon=icon,
            type="primary" if view == label else "secondary",
            use_container_width=True,
            key=f"admin_nav_{label}",
        ):
            st.session_state["admin_view"] = label
            st.rerun()

    st.subheader(view)
    users_endpoint = "/admin/users"
    user_columns = ("id", "username", "email", "role")
    contracts_endpoint = "/admin/contracts"
    contract_columns = ("contract_id", "title", "status", "user_id", "uploaded_at")

    if view == "Dashboard":
        users = get_admin_records(users_endpoint, token, ("role",))
        contracts = get_admin_records(contracts_endpoint, token, ("status",))
        accounts_metric, admins_metric, contracts_metric = st.columns(3)
        if users is not None:
            accounts_metric.metric("Registered accounts", len(users))
            admins_metric.metric("Administrators", sum(user["role"] == "admin" for user in users))
        if contracts is not None:
            contracts_metric.metric("Contracts", len(contracts))
        return

    sections = {
        "Account management": (users_endpoint, user_columns, "No accounts found."),
        "Contract metadata": (contracts_endpoint, contract_columns, "No contracts found."),
        "Audit log": (
            "/admin/audit-logs",
            ("id", "user_id", "contract_id", "action", "timestamp"),
            "No audit events found.",
        ),
    }
    path, columns, empty_message = sections[view]
    records = get_admin_records(path, token, columns)
    if records:
        st.dataframe(records, hide_index=True, use_container_width=True)
    elif records is not None:
        st.info(empty_message)


def clear_session() -> None:
    for key in (
        "auth", "pending_upload", "uploaded_contract_id", "upload_form_revision",
        "contract_analysis", "pdf_report", "workspace_view", "admin_view",
    ):
        st.session_state.pop(key, None)


def render_workspace() -> None:
    auth = st.session_state["auth"]
    with st.container(key="contract_workspace"):
        artwork = Path(__file__).with_name("assets") / "contract-art.png"
        image = b64encode(artwork.read_bytes()).decode("ascii")
        st.markdown(
            '<div class="workspace-banner">'
            '<div class="workspace-banner-art" aria-hidden="true">'
            f'<img src="data:image/png;base64,{image}" alt=""></div>'
            '<h1>AI Contract Compliance Checker</h1></div>',
            unsafe_allow_html=True,
        )
        st.text(f"Signed in as {auth['user']['username']}")
        if auth["user"].get("role") == "admin":
            if st.button("Sign out"):
                clear_session()
                st.rerun()
            render_admin_workspace(auth["token"])
            return

        view = st.session_state.get("workspace_view", "upload")
        upload, history, account = st.columns([1, 1, 0.7])
        if upload.button(
            "Analyze a contract", type="primary" if view == "upload" else "secondary",
            use_container_width=True,
        ):
            st.session_state["workspace_view"] = "upload"
            st.rerun()
        if history.button(
            "Contract history", type="primary" if view == "history" else "secondary",
            use_container_width=True,
        ):
            st.session_state["workspace_view"] = "history"
            st.rerun()
        if account.button("Sign out", use_container_width=True):
            clear_session()
            st.rerun()

        if view == "history":
            render_contract_history(auth["token"])
        else:
            render_contract_upload(auth["token"])
            render_contract_analysis(auth["token"])


def render_login() -> None:
    st.title("Sign in")
    with st.form("sign_in", border=False, clear_on_submit=True):
        email = st.text_input("Email address").strip()
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)

    if not submitted:
        return
    if not email or not password:
        st.error("Please enter both your email address and password.")
        return
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        st.error("Please enter a valid email address.")
        return
    try:
        token, user = sign_in(email, password)
    except PermissionError:
        st.error("Invalid email or password.")
        return
    except requests.exceptions.RequestException:
        st.error("Could not reach the sign-in service. Please try again.")
        return
    except (KeyError, TypeError, ValueError):
        st.error("Sign-in is temporarily unavailable. Please try again.")
        return

    if user.get("role") not in ("user", "admin"):
        st.error("Sign-in is temporarily unavailable. Please try again.")
        return

    st.session_state["auth"] = {"token": token, "user": user}
    st.rerun()


def render_registration() -> None:
    st.title("Create an account")
    with st.form("registration", border=False, clear_on_submit=True):
        username = st.text_input("Username", max_chars=50).strip()
        email = st.text_input("Email address").strip()
        password = st.text_input("Password", type="password", max_chars=72)
        confirmation = st.text_input("Confirm password", type="password", max_chars=72)
        submitted = st.form_submit_button("Create account", type="primary", use_container_width=True)

    if not submitted:
        return
    if not 3 <= len(username) <= 50:
        st.error("Use a username between 3 and 50 characters.")
        return
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        st.error("Please enter a valid email address.")
        return
    if len(password) < 8 or len(password.encode("utf-8")) > 72:
        st.error("Use at least 8 characters and at most 72 bytes for your password.")
        return
    if password != confirmation:
        st.error("The passwords do not match.")
        return

    try:
        response = requests.post(
            f"{api_url}/register",
            json={"username": username, "email": email, "password": password},
            timeout=(5, 15),
            allow_redirects=False,
        )
    except requests.exceptions.RequestException:
        st.error("Could not reach the registration service. Please try again.")
        return

    if response.status_code == 400:
        st.error("This username or email address is already registered.")
    elif response.status_code == 422:
        st.error("Check your username, email address, and password and try again.")
    elif response.status_code == 201:
        st.session_state["registered"] = True
        st.session_state["auth_page"] = "sign_in"
        st.rerun()
    else:
        st.error("Registration is temporarily unavailable. Please try again.")


if "auth" in st.session_state:
    render_workspace()
else:
    with st.container(key="auth_layout"):
        form_column, artwork_column = st.columns([1, 1.08], gap="large", vertical_alignment="center")
        with form_column, st.container(key="auth_card"):
            st.markdown(
                '<div class="brand"><span class="brand-icon" aria-hidden="true">✓</span>'
                'AI Contract Compliance Checker</div>',
                unsafe_allow_html=True,
            )
            if st.session_state.pop("session_expired", False):
                st.warning("Your session expired. Please sign in again.")
            registering = st.session_state.get("auth_page") == "register"
            if registering:
                render_registration()
            else:
                if st.session_state.pop("registered", False):
                    st.success("Account created. Sign in with your email and password.")
                render_login()

            with st.container(key="auth_switch"):
                label = "Back to sign in" if registering else "Create an account"
                if st.button(label, type="tertiary"):
                    st.session_state["auth_page"] = "sign_in" if registering else "register"
                    st.rerun()

        with artwork_column:
            artwork = Path(__file__).with_name("assets") / "contract-art.png"
            image = b64encode(artwork.read_bytes()).decode("ascii")
            st.markdown(
                '<figure class="contract-panel"><div class="contract-artwork">'
                f'<img src="data:image/png;base64,{image}" alt="Contract papers with a verification seal">'
                '</div><figcaption>Review contracts with clarity.</figcaption></figure>',
                unsafe_allow_html=True,
            )
