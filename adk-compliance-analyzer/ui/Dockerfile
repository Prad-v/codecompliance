# Build stage
FROM node:20-alpine AS build
WORKDIR /ui
COPY package*.json ./
COPY tsconfig*.json ./
COPY vite.config.ts index.html ./
COPY src ./src
RUN npm install
RUN npm run build

# Serve stage
FROM nginx:alpine
COPY --from=build /ui/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
