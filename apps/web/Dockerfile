FROM node:22-alpine AS build

WORKDIR /workspace
COPY package.json package-lock.json ./
COPY apps/web/package.json ./apps/web/package.json
RUN npm ci

COPY apps/web ./apps/web
COPY data/products ./data/products
RUN npm run build --workspace @smart-description/web

EXPOSE 4173
CMD ["npm", "run", "preview", "--workspace", "@smart-description/web", "--", "--host", "0.0.0.0"]
