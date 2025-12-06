#!/bin/bash
# Setup HTTPS with Nginx and SSL for Puldon API
# This script sets up a reverse proxy with SSL

set -e

echo "🔐 Setting up HTTPS for Puldon API..."
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo -e "${RED}❌ Please run as root (use sudo)${NC}"
    exit 1
fi

# Get domain or IP
echo -e "${YELLOW}Do you have a domain name? (e.g., api.puldon.com)${NC}"
echo "If yes, enter your domain. If no, press Enter to use IP address with self-signed certificate."
read -p "Domain (or press Enter for IP): " DOMAIN

if [ -z "$DOMAIN" ]; then
    # Use IP address
    DOMAIN="151.245.140.91"
    USE_SELF_SIGNED=true
    echo -e "${YELLOW}📝 Using IP address: $DOMAIN${NC}"
    echo -e "${YELLOW}⚠️  Self-signed certificate will be created (browser will show warning)${NC}"
else
    USE_SELF_SIGNED=false
    echo -e "${GREEN}✅ Using domain: $DOMAIN${NC}"
fi

echo ""
echo "📦 Installing nginx..."
apt-get update -qq
apt-get install -y nginx

echo ""
echo "📦 Installing certbot (for SSL)..."
apt-get install -y certbot python3-certbot-nginx

echo ""
echo "🔧 Configuring nginx..."

# Create nginx config
cat > /etc/nginx/sites-available/puldon <<EOF
server {
    listen 80;
    server_name $DOMAIN;

    # Redirect HTTP to HTTPS
    return 301 https://\$server_name\$request_uri;
}

server {
    listen 443 ssl http2;
    server_name $DOMAIN;

    # SSL Configuration (will be updated by certbot or self-signed)
    ssl_certificate /etc/nginx/ssl/puldon.crt;
    ssl_certificate_key /etc/nginx/ssl/puldon.key;
    
    # SSL Security Settings
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers on;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_session_timeout 10m;
    ssl_session_cache shared:SSL:10m;
    ssl_session_tickets off;

    # Security Headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";

    # Proxy settings
    client_max_body_size 10M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }

    # Static files (for monitoring dashboard assets)
    location /static/ {
        alias /root/fintech/static/;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }
}
EOF

# Enable the site
ln -sf /etc/nginx/sites-available/puldon /etc/nginx/sites-enabled/
rm -f /etc/nginx/sites-enabled/default

echo ""
if [ "$USE_SELF_SIGNED" = true ]; then
    echo "🔐 Creating self-signed SSL certificate..."
    mkdir -p /etc/nginx/ssl
    
    # Generate self-signed certificate
    openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
        -keyout /etc/nginx/ssl/puldon.key \
        -out /etc/nginx/ssl/puldon.crt \
        -subj "/C=US/ST=State/L=City/O=Organization/CN=$DOMAIN"
    
    echo -e "${GREEN}✅ Self-signed certificate created${NC}"
    echo -e "${YELLOW}⚠️  Note: Browsers will show a security warning. This is normal for self-signed certificates.${NC}"
    echo -e "${YELLOW}   Users need to click 'Advanced' → 'Proceed to site' or similar.${NC}"
else
    echo "🔐 Getting Let's Encrypt SSL certificate..."
    
    # Stop nginx temporarily
    systemctl stop nginx
    
    # Get SSL certificate
    certbot certonly --standalone -d $DOMAIN --non-interactive --agree-tos --register-unsafely-without-email || {
        echo -e "${RED}❌ Failed to get SSL certificate${NC}"
        echo -e "${YELLOW}💡 Make sure:${NC}"
        echo "   1. DNS points to this server's IP"
        echo "   2. Port 80 and 443 are open in firewall"
        echo "   3. Domain is correctly configured"
        exit 1
    }
    
    # Update nginx config to use Let's Encrypt certificates
    sed -i "s|ssl_certificate /etc/nginx/ssl/puldon.crt;|ssl_certificate /etc/letsencrypt/live/$DOMAIN/fullchain.pem;|" /etc/nginx/sites-available/puldon
    sed -i "s|ssl_certificate_key /etc/nginx/ssl/puldon.key;|ssl_certificate_key /etc/letsencrypt/live/$DOMAIN/privkey.pem;|" /etc/nginx/sites-available/puldon
    
    # Setup auto-renewal
    echo "0 0,12 * * * root certbot renew --quiet" > /etc/cron.d/certbot-renew
    
    echo -e "${GREEN}✅ Let's Encrypt certificate obtained${NC}"
fi

echo ""
echo "🔧 Testing nginx configuration..."
nginx -t

echo ""
echo "🚀 Starting nginx..."
systemctl enable nginx
systemctl restart nginx

echo ""
echo "✅ Checking nginx status..."
systemctl status nginx --no-pager | head -n 5

echo ""
echo "🔥 Setting up firewall..."
ufw allow 'Nginx Full' 2>/dev/null || echo "   (firewall not configured, skipping)"

echo ""
echo "═══════════════════════════════════════════════════════════"
echo -e "${GREEN}✅ HTTPS Setup Complete!${NC}"
echo "═══════════════════════════════════════════════════════════"
echo ""
echo -e "${GREEN}🌐 Your API is now accessible at:${NC}"
echo ""
echo -e "   ${GREEN}HTTPS URL: https://$DOMAIN${NC}"
echo ""
echo -e "${GREEN}📊 Monitoring Dashboard:${NC}"
echo ""
echo -e "   ${GREEN}https://$DOMAIN/monitoring/dashboard${NC}"
echo ""
echo -e "${GREEN}📚 API Documentation:${NC}"
echo ""
echo -e "   ${GREEN}https://$DOMAIN/docs${NC}"
echo ""
echo "═══════════════════════════════════════════════════════════"
echo ""

if [ "$USE_SELF_SIGNED" = true ]; then
    echo -e "${YELLOW}⚠️  IMPORTANT - Self-Signed Certificate Warning:${NC}"
    echo ""
    echo "   Your browser will show a security warning because we're using"
    echo "   a self-signed certificate. This is normal and safe for testing."
    echo ""
    echo "   To access the site:"
    echo "   1. Open https://$DOMAIN in your browser"
    echo "   2. Click 'Advanced' or 'Show Details'"
    echo "   3. Click 'Proceed to site' or 'Accept Risk and Continue'"
    echo ""
    echo "   For production, get a domain name and run this script again"
    echo "   to get a real Let's Encrypt certificate (no warning)."
    echo ""
fi

echo "🎯 Next Steps:"
echo ""
echo "1. Make sure your FastAPI app is running:"
echo "   cd /root/fintech"
echo "   source venv/bin/activate"
echo "   uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
echo ""
echo "2. Test the HTTPS connection:"
echo "   curl -k https://$DOMAIN/health"
echo ""
echo "3. Open in browser:"
echo "   https://$DOMAIN/monitoring/dashboard"
echo ""
echo "✨ Done!"

