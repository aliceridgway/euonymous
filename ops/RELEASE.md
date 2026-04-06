## Release procedure (EC2 + systemd + gunicorn)

This assumes:

- code is deployed to `/srv/euonymous`
- backend virtualenv is in `/srv/euonymous/backend/.venv`
- backend env file is `/etc/euonymous/backend.env`
- systemd unit is installed as `euonymous-backend.service`

### 1) Apply database migrations

```bash
cd /srv/euonymous/backend
source .venv/bin/activate
export DJANGO_SETTINGS_MODULE=config.settings
python manage.py migrate
```

### 2) Collect static assets (WhiteNoise)

```bash
cd /srv/euonymous/backend
source .venv/bin/activate
python manage.py collectstatic --noinput
```

### 3) Restart the backend

```bash
sudo systemctl restart euonymous-backend
sudo systemctl status euonymous-backend --no-pager
```

### 4) Verify

```bash
curl -fsS https://api.example.com/health/
sudo journalctl -u euonymous-backend -n 200 --no-pager
```

### Rollback notes

- Application code can be rolled back by redeploying the previous build and restarting.
- Database migrations are generally forward-only unless you design explicit rollback migrations.

