# Architecture
`Dashboard → REST API → SQLite prototype store → hybrid scoring engine → alert + audit workflow`

The scoring engine blends a context feature anomaly score (Isolation Forest), utilisation/progress mismatch, delivery risk and fixed demonstration signals. In production, replace SQLite with PostgreSQL/PostGIS, enforce OIDC/RBAC, integrate authorised upstream APIs, and add model registry/drift governance.
