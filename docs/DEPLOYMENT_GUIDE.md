# NigraniAI Deployment Guide

## SIH demonstration (current)
```bash
# Terminal 1
cd apps/api
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8002

# Terminal 2
cd apps/web
npm install
npm run dev -- --host 0.0.0.0
```
Open the web application on port 5173. API documentation is at port 8002 `/docs`.

## Pilot deployment without Docker
1. Build React client: `npm run build`.
2. Serve `apps/web/dist` through Nginx with HTTPS.
3. Run FastAPI using `gunicorn -k uvicorn.workers.UvicornWorker` under a `systemd` service.
4. Use managed PostgreSQL + PostGIS; set `DATABASE_URL` in a secret store.
5. Reverse-proxy `/api` from Nginx to the private API service.
6. Replace development role headers with approved OIDC SSO/JWT validation.
7. Store documents and evidence in approved object storage; do not place sensitive evidence in the web server filesystem.

## AWS mapping
- React: S3 + CloudFront or Amplify
- API: EC2/Elastic Beanstalk/ECS
- Database: RDS PostgreSQL with PostGIS
- Files: S3 with KMS encryption
- Identity: Cognito or approved OIDC provider
- Secrets: AWS Secrets Manager
- Logs: CloudWatch

## Government-cloud mapping
- Static UI: approved web hosting/CDN
- API: VM, OpenShift or approved application platform
- Database: approved PostgreSQL/PostGIS service
- Identity: government SSO/OIDC
- Secrets, logs, backups, SIEM: as prescribed by hosting authority

## Production readiness gate
- [ ] Authorised data-sharing agreement and field dictionary
- [ ] DPIA/security review and retention policy
- [ ] OIDC, MFA and role/geographic claims
- [ ] TLS, backups, monitoring, patch management and vulnerability scans
- [ ] Human-reviewed alert calibration and documented model card
- [ ] Accessibility and multilingual acceptance testing
