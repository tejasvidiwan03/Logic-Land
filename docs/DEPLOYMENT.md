# Deployment guide

## 1. Local / single-host Docker

```bash
# Backend
cp backend/.env.example backend/.env     # then fill in GEMINI_API_KEY, JWT_SECRET_KEY

# Build & run everything
docker compose up -d --build

# Check health
curl http://localhost:8000/api/health/live
curl http://localhost:8080/healthz

# Logs
docker compose logs -f backend
docker compose logs -f frontend

# Stop (keeps the SQLite volume)
docker compose down

# Stop AND wipe the database volume
docker compose down -v
```

Individual image builds (no compose):

```bash
docker build -t logicland-backend ./backend
docker run -d --name logicland-backend -p 8000:8000 \
  --env-file backend/.env \
  -v logicland_db_data:/app/data \
  logicland-backend

docker build -t logicland-frontend \
  --build-arg VITE_API_BASE_URL=https://api.logicland.example.com \
  ./frontend
docker run -d --name logicland-frontend -p 8080:8080 logicland-frontend
```

---

## 2. AWS EC2 (simplest — a single VM running docker-compose)

Good for early-stage / low-traffic deployments where you want full control.

1. Launch an EC2 instance (Amazon Linux 2023, `t3.small` or larger),
   attach a security group allowing 80/443 inbound (and 22 from your IP
   only), and an IAM instance profile with `secretsmanager:GetSecretValue`
   for the two secrets from `AWS_SETUP.md`.
2. Attach a small **EBS volume** (or just use the root volume) — this is
   what makes the SQLite data durable across instance stop/start; a
   docker named volume alone survives container restarts but not
   instance termination, so back it with real EBS.
3. Install Docker + the compose plugin, `git clone` the repo, populate
   `backend/.env` (or pull secrets via the instance profile in a small
   boot script), then:
   ```bash
   docker compose up -d --build
   ```
4. Put an **Application Load Balancer** in front of the instance (target
   group health check → `/api/health/ready` for the backend, `/healthz`
   for the frontend), request an ACM certificate for your domain, attach
   it to the ALB's HTTPS (443) listener, and redirect HTTP→HTTPS.
5. **Route 53**: create an A/ALIAS record pointing your domain at the
   ALB.
6. Optionally put **CloudFront** in front of the ALB for the frontend
   (static asset caching + edge TLS termination) — see the CloudFront
   section below.

This path scales vertically only (bigger instance) unless you later move
to an Auto Scaling Group behind the same ALB, in which case move SQLite
off the instance (see the note in Elastic Beanstalk section) since local
disk state doesn't survive across multiple instances.

---

## 3. AWS App Runner (fully managed, least ops)

Best for: you want to just push a container and get a URL, autoscaling,
and a managed HTTPS endpoint with zero load balancer setup.

```bash
aws apprunner create-service \
  --service-name logicland-backend \
  --source-configuration '{
    "ImageRepository": {
      "ImageIdentifier": "<ACCOUNT_ID>.dkr.ecr.<REGION>.amazonaws.com/logicland-backend:latest",
      "ImageRepositoryType": "ECR",
      "ImageConfiguration": {
        "Port": "8000",
        "RuntimeEnvironmentSecrets": {
          "GEMINI_API_KEY": "arn:aws:secretsmanager:...:secret:logicland/gemini-api-key",
          "JWT_SECRET_KEY": "arn:aws:secretsmanager:...:secret:logicland/jwt-secret-key"
        },
        "RuntimeEnvironmentVariables": {
          "ENVIRONMENT": "production",
          "DEBUG": "false",
          "LOG_FORMAT": "json",
          "TRUST_PROXY_HEADERS": "true",
          "ALLOWED_HOSTS": "api.logicland.example.com",
          "CORS_ORIGINS": "https://logicland.example.com"
        }
      }
    },
    "AutoDeploymentsEnabled": true
  }' \
  --instance-configuration '{"Cpu": "1 vCPU", "Memory": "2 GB"}' \
  --health-check-configuration '{
    "Protocol": "HTTP", "Path": "/api/health/ready",
    "Interval": 10, "Timeout": 5, "HealthyThreshold": 2, "UnhealthyThreshold": 3
  }'
```

**Important limitation**: App Runner instances have ephemeral local
storage — a redeploy or scale-out event does **not** preserve
`/app/data/logicland.db`. For a real production App Runner deployment,
either:
- mount an **EFS** access point into the App Runner service (supported
  since 2023) at `/app/data`, or
- migrate `DATABASE_URL` to a managed database (e.g. Amazon RDS for
  Postgres) — the SQLAlchemy async layer already isolates all DB access
  behind `app/database.py`, so this is a driver + connection-string swap,
  not a rewrite.

App Runner auto-provisions HTTPS on its `*.awsapprunner.com` domain; map
your own domain via **Route 53** + the App Runner custom domain feature
(App Runner issues/renews the ACM cert for you automatically).

---

## 4. AWS Elastic Beanstalk (multi-container Docker platform)

Good middle ground: managed scaling/health/rollback like App Runner, but
more configuration control (ALB, security groups, `.ebextensions`).

```bash
eb init logicland --platform "Docker running on 64bit Amazon Linux 2023" --region us-east-1
eb create logicland-production --envvars ENVIRONMENT=production,DEBUG=false,LOG_FORMAT=json
eb deploy
```

Use a `Dockerrun.aws.json` (v2, multi-container) pointing at both ECR
images, or point EB at the repo root `docker-compose.yml` directly
(EB's Docker Compose support). Attach environment variables/secrets the
same way as the App Runner example. For persistence, attach an **EFS**
volume via `.ebextensions` (same reasoning as App Runner above — EB's
instances are part of an Auto Scaling Group, so local disk isn't safe
for the SQLite file once you run more than one instance).

Beanstalk provisions an ALB automatically; attach your ACM certificate to
its HTTPS listener via the EB console/`.ebextensions`, and point Route 53
at the environment's ALB the same way as the EC2 section.

---

## 5. CloudFront (CDN in front of the frontend)

```bash
aws cloudfront create-distribution \
  --origin-domain-name <alb-or-frontend-origin>.amazonaws.com \
  --default-root-object index.html
```

- Origin: the ALB (EC2 path) or the frontend App Runner/EB URL.
- Behaviors: cache `*.js`/`*.css`/fonts/images aggressively (the nginx
  config already sets `Cache-Control: public, immutable` on hashed
  assets — let CloudFront respect those headers); set the default
  behavior (`/`) to a short/no cache so `index.html` always revalidates
  (matches the nginx `no-cache` setting for `/`).
- Attach the ACM certificate from `AWS_SETUP.md` (must be in
  `us-east-1` for CloudFront regardless of where your origin lives).
- Point Route 53 at the distribution with an **A/ALIAS** record.

## 6. Route 53 + HTTPS summary

| Component        | HTTPS termination point                     |
|-------------------|----------------------------------------------|
| EC2 + ALB          | ALB HTTPS listener (ACM cert)                |
| App Runner         | Built-in, auto-managed cert on custom domain |
| Elastic Beanstalk   | Environment's ALB HTTPS listener (ACM cert)  |
| + CloudFront (opt.) | Edge TLS termination (ACM cert, us-east-1)   |

In every case, the backend itself never terminates TLS — it always sits
behind a proxy/load balancer, which is exactly why `TRUST_PROXY_HEADERS`
exists (see `app/core/rate_limit.py` and the `X-Forwarded-For` handling)
and why `forwarded_allow_ips` is configurable in `gunicorn_conf.py`.
