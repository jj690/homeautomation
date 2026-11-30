# Landing Page / Dashboard UI

This directory contains a simple landing page and Nginx configuration for the Home Automation project.

## Overview

When you access your server's IP address (without a port), you'll be presented with a beautiful dashboard page that shows links to all your services:

- **Home Assistant** - Smart home automation and control
- **Adminer** - Database management interface  
- **Shift Planner** - Shift planning and scheduling
- **Unifi Network** - Network management and monitoring

## Files

- `index.html` - The landing page with service links and styling
- `nginx.conf` - Nginx configuration that serves the landing page and proxies requests to services

## How it works

A new Nginx service has been added to your `docker-compose.yml` that:

1. Listens on port 80 (HTTP without port number)
2. Serves the landing page at the root path (`/`)
3. Can proxy requests to other services if needed

## Accessing the Dashboard

Simply navigate to:
```
http://<your-server-ip>/
```

Or just the IP without any path:
```
http://<your-server-ip>
```

## Usage

The landing page is fully automatic - just start your containers with:

```bash
docker-compose up -d
```

The Nginx service will start along with your other services and serve the dashboard on port 80.

## Customization

To add more services or modify the dashboard:

1. Edit `index.html` to add new service cards
2. The HTML includes styling for a responsive grid layout
3. Update links as needed to point to your services
