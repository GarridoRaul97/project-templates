# syntax=docker/dockerfile:1
# Imagen de PROJECT TEMPLATE.
#
# El build de Astro se ejecuta en el runner de CI (`npm run build` en build:app)
# y se empaqueta el `dist/` resultante. Así la imagen no compila en servidores
# cuyo CPU no soporta las instrucciones que exige Rolldown/Vite.
#
# Requisito: ejecutar `npm run build` antes de `docker build` en local.

ARG NODE_IMAGE=node:24.15.0-bookworm-slim

FROM ${NODE_IMAGE} AS deps
WORKDIR /app
ENV npm_config_update_notifier=false \
    npm_config_fund=false \
    npm_config_audit=false
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

FROM ${NODE_IMAGE} AS runtime
ARG APP_COMMIT=unknown
ARG HEALTH_PATH=/api/health.json
ENV NODE_ENV=production \
    HOST=0.0.0.0 \
    PORT=8080 \
    APP_COMMIT=${APP_COMMIT} \
    HEALTH_PATH=${HEALTH_PATH}
WORKDIR /app
COPY --from=deps --chown=node:node /app/node_modules ./node_modules
COPY --chown=node:node dist ./dist
COPY --chown=node:node package.json ./package.json
USER node
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD node -e "fetch('http://127.0.0.1:'+(process.env.PORT||8080)+(process.env.HEALTH_PATH||'/api/health.json')).then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
LABEL org.opencontainers.image.title="Project Template" \
      org.opencontainers.image.description="Aplicacion de ejemplo (Astro SSR)" \
      org.opencontainers.image.revision="${APP_COMMIT}" \
      org.opencontainers.image.source="https://github.com/OWNER/REPO"
CMD ["node", "./dist/server/entry.mjs"]
