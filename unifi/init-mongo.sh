#!/bin/bash

mongosh <<EOF
use admin
db.auth("${MONGO_INITDB_ROOT_USERNAME}", "${MONGO_INITDB_ROOT_PASSWORD}")
db.createUser({
    user: "${MONGO_USER}",
    pwd: "${MONGO_PASS}",
    roles: [
        "clusterMonitor",
        { db: "unifi", role: "dbOwner" },
        { db: "unifi_stat", role: "dbOwner" },
        { db: "unifi_audit", role: "dbOwner" },
        { db: "unifi_restore", role: "dbOwner" }
    ]
})
EOF