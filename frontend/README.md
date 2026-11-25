# Contract Checker sign-in

Start the FastAPI service first using the instructions in the backend README.
From this directory, install and run Streamlit:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

By default, Streamlit contacts FastAPI at `http://127.0.0.1:8000`. Set
`CONTRACT_API_URL` in the Streamlit server environment if FastAPI uses another
address. Use HTTPS when the services communicate across a network.

Sign in with an existing backend account. To create a test account against a
local test database, call `POST /register` from the FastAPI `/docs` page.
