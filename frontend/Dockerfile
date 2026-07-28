# ============================================================================
# LogicLand Frontend — multi-stage production build
#   Stage 1: build the static Vite bundle with Node
#   Stage 2: serve it with a hardened, minimal Nginx image
# ============================================================================

# ---- Stage 1: build -------------------------------------------------------
FROM node:20-alpine AS build
WORKDIR /app

# Install deps first (layer caching)
COPY package.json package-lock.json* ./
RUN npm ci --no-audit --no-fund || npm install --no-audit --no-fund

COPY . .

# Allow the API base URL to be baked in at build time for production builds,
# e.g. --build-arg VITE_API_BASE_URL=https://api.logicland.example.com
ARG VITE_API_BASE_URL=""
ENV VITE_API_BASE_URL=${VITE_API_BASE_URL}

RUN npm run build

# ---- Stage 2: serve --------------------------------------------------------
FROM nginx:1.27-alpine AS runtime

# Run as a non-root user
RUN addgroup -S webapp && adduser -S webapp -G webapp \
    && rm -rf /usr/share/nginx/html/* \
    && rm /etc/nginx/conf.d/default.conf

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

# Nginx needs to write to these at runtime
RUN mkdir -p /var/cache/nginx /var/run \
    && chown -R webapp:webapp /var/cache/nginx /var/run /usr/share/nginx/html /etc/nginx/conf.d

USER webapp

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget -qO- http://127.0.0.1:8080/healthz || exit 1

CMD ["nginx", "-g", "daemon off;"]
