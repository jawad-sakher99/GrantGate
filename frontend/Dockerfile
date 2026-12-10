FROM node:22-slim AS dev
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

FROM dev AS build
RUN npm run build

# Production: the built files served by the HTTPS proxy.
FROM caddy:2 AS static
COPY --from=build /app/dist /srv
