FROM node:22-bookworm-slim@sha256:be979e5523c76fa4d5ca4ebd3099078f220aa47ec39c48ad5b5df9314debd6eb
WORKDIR /opt/bench
COPY jspdf/package.json jspdf/package-lock.json ./
RUN npm ci --omit=dev --no-audit --no-fund
COPY jspdf_server.mjs .
USER node
ENTRYPOINT ["node", "jspdf_server.mjs"]
