# --- Base con dependencias instaladas ---------------------------------------
FROM node:22-alpine AS base
WORKDIR /app
# npm ci instala exactamente lo del lockfile: builds reproducibles
COPY package.json package-lock.json ./
RUN npm ci
COPY . .

# --- Desarrollo: Vite con recarga al guardar ---------------------------------
FROM base AS dev
EXPOSE 5173
CMD ["npm", "run", "dev"]

# --- Produccion: build estatico servido por nginx ----------------------------
FROM base AS build
# Vite congela las VITE_* al compilar: tienen que llegar como ARG aqui
ARG VITE_APP_NOMBRE=Plantilla
ENV VITE_APP_NOMBRE=$VITE_APP_NOMBRE
RUN npm run build

FROM nginx:alpine AS prod
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
