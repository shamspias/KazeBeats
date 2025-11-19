#!/bin/bash
# Database Backup Script for KazeBeats
# This script creates backups of the PostgreSQL database

set -e

# Configuration
BACKUP_DIR="/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="${BACKUP_DIR}/kazebeats_backup_${TIMESTAMP}.sql"
KEEP_BACKUPS=7  # Number of backups to keep

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

echo "🗄️  KazeBeats Database Backup"
echo "============================"

# Create backup directory if it doesn't exist
mkdir -p ${BACKUP_DIR}

# Perform backup
echo "Creating backup: ${BACKUP_FILE}"

if [ -z "$PGHOST" ]; then
    echo -e "${RED}Error: PGHOST not set${NC}"
    exit 1
fi

pg_dump -h ${PGHOST} \
    -U ${PGUSER} \
    -d ${PGDATABASE} \
    -F c \
    -f ${BACKUP_FILE}

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✓ Backup created successfully${NC}"

    # Compress the backup
    gzip ${BACKUP_FILE}
    echo -e "${GREEN}✓ Backup compressed${NC}"

    # Remove old backups
    echo "Cleaning up old backups (keeping last ${KEEP_BACKUPS})..."
    cd ${BACKUP_DIR}
    ls -t kazebeats_backup_*.sql.gz | tail -n +$((KEEP_BACKUPS + 1)) | xargs -r rm
    echo -e "${GREEN}✓ Cleanup complete${NC}"

    # Show backup size
    BACKUP_SIZE=$(du -h ${BACKUP_FILE}.gz | cut -f1)
    echo "Backup size: ${BACKUP_SIZE}"
else
    echo -e "${RED}✗ Backup failed${NC}"
    exit 1
fi

echo "✅ Backup completed successfully"
