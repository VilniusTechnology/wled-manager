# WLED Manager - Production Deployment Guide

This guide covers deploying WLED Manager to production environments.

## Deployment Methods

- **[Docker Deployment](docker.md)** - Using Docker Compose for standalone deployments
- **[Kubernetes Deployment](kubernetes.md)** - For orchestrated container environments

## Prerequisites

- A configured `.env` file based on `.env.example`
- Access to your target deployment environment

## Persistent Storage

Both deployment methods use persistent volumes for:

- **Database**: SQLite database at `/app/database/`
- **Backups**: Device configuration backups at `/app/backups/`

### Kubernetes (production)

Storage is **NFS-backed**, matching the Tasmota manager so data is durable and
not tied to a single node:

```yaml
volumes:
  - name: nfs-data
    nfs:
      server: 192.168.0.91
      path: /share/kube-volumes/wled-manager
```

Mounted as `backups` → `/app/backups` and `database` → `/app/database` subPaths.
Because the pods run as root on this cluster, the NFS directories must be
writable by root (`chmod 777`); the Tasmota manager uses the same convention.

> **Migration note:** this replaced an earlier node-local `hostPath`
> (`/mnt/data/wled-manager`). Existing data was copied to the NFS share before
> the switch; historical files not present in the live dataset were preserved
> under `.../wled-manager/_orphan_backups/`.

## Health Checks

The API exposes health endpoints:

- `GET /health` - Basic health check
- `GET /api/schedulers/status` - Scheduler status

## Security Considerations

- Keep `.env` file secure and never commit it
- Use HTTPS in production with a reverse proxy
- Restrict network access to the management interface
- Regularly update to the latest version
