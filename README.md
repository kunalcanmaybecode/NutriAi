# NutriAI

NutriAI uses a Streamlit frontend and a FastAPI backend. The API uses HTTP Basic authentication and keeps meal and chat data separated by username.

## Run locally

For one account, set these values in the environment used to start the backend:

```text
NUTRIAI_USERNAME=your-login-name
NUTRIAI_PASSWORD=use-a-long-unique-password
```

To allow multiple accounts, set `NUTRIAI_USERS_JSON` to a JSON object of usernames and passwords instead. For example: `{"Kunal":"use-a-long-password","Alex":"another-long-password"}`. Store these as environment settings or secrets; users sign in with their configured username and password. The current database rows are assigned to the existing `NUTRIAI_USERNAME` account (Kunal in the local setup) when the ownership columns are added.

Start the API with `uvicorn main:app --host 0.0.0.0 --port 8000` and the UI with `streamlit run app.py`. Set `API_URL` for the UI if the API is not at `http://127.0.0.1:8000`.

## Azure configuration

Configure `NUTRIAI_USERS_JSON` as an application setting on the API service, and set `API_URL` on the Streamlit service to the API's HTTPS URL. Keep the API behind HTTPS because HTTP Basic sends credentials with each request. `/health` remains public for platform health probes; the chat, thread, stats, and meal reset routes require authentication.

Use Azure's application settings or Key Vault references for secrets. Do not commit credentials to the repository.
