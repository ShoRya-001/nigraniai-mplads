# Host NigraniAI on Render — SIH Demo Guide

## Important data rule
Hosting the app does **not** grant permission to scrape, download or access private MPLADS/eSAKSHI data. Use only an official public export/download supplied by the MPLADS dashboard, or an authorised API/data-sharing arrangement. Upload that file through **Data Control Centre** using the appropriate profile.

## 1. Publish project to GitHub
1. Create a private GitHub repository named `nigraniai-mplads`.
2. Upload/push the project folder; do not upload `.env`, real datasets, database files, screenshots containing sensitive data, or credentials.
3. Confirm `render.yaml` is at the repository root.

## 2. Create Render services
1. Sign in at Render using your account.
2. Select **New → Blueprint**.
3. Connect the GitHub repository and select it.
4. Render reads `render.yaml` and creates: `nigraniai-api`, `nigraniai-web`, and `nigraniai-db`.
5. Wait for the database and API to finish deploying.

## 3. Set API and web URLs
After deployment, copy the API URL, for example `https://nigraniai-api.onrender.com`.

In the **nigraniai-web** service environment variables set:
```
VITE_API_URL=https://nigraniai-api.onrender.com
```
Redeploy the static web service.

Copy the static-site URL, for example `https://nigraniai-web.onrender.com`.

In the **nigraniai-api** environment variables set:
```
CORS_ORIGINS=https://nigraniai-web.onrender.com
```
Redeploy the API service.

## 4. Verify
Open:
- `https://YOUR-API.onrender.com/health`
- `https://YOUR-API.onrender.com/docs`
- `https://YOUR-WEB.onrender.com`

The dashboard should show live alerts. If it says service unavailable, check the API URL and CORS value.

## 5. Use official MPLADS export data
1. Open the official MPLADS dashboard.
2. Use its official filter and Export/CSV/Excel option where available.
3. Do not scrape pages or bypass access controls.
4. In NigraniAI, open **Data Control Centre**.
5. Choose the matching profile: MoSPI portfolio export, Work Register, Financial Payments, Physical Progress, or Asset Inspection.
6. Upload, inspect validation result, and approve only authorised records.

## Free-tier note
Render free services may sleep after inactivity. For SIH, open the application a few minutes before presenting. Use synthetic data only on public/demo hosting.

## Before handling real government data
Move to an approved cloud/data-centre environment, use government OIDC/SSO, PostgreSQL/PostGIS, backups, secret management, formal security review and an authorised data-sharing agreement.
