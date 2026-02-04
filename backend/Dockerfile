FROM node:18-alpine

WORKDIR /app

# Copy package files terlebih dahulu
COPY package*.json ./

# Install dependencies dengan cache untuk development
RUN npm install --production=false

# Copy source code
COPY . .

# Expose port
EXPOSE 3000

# Command untuk development (akan di-override oleh docker-compose jika ada volume)
CMD ["npm", "start"]