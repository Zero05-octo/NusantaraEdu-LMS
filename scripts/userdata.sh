#!/bin/bash
set -e
exec > >(tee /var/log/user-data.log|logger -t user-data -s 2>/dev/console) 2>&1

# 1. System Updates & Dependencies (Amazon Linux 2023)
dnf update -y
dnf install -y python3 python3-pip unzip amazon-efs-utils mariadb105

# 2. Mount Amazon EFS Shared Storage at /mnt/efs/uploads
EFS_ID="<YOUR_EFS_FILE_SYSTEM_ID>"
mkdir -p /mnt/efs/uploads
if [ "$EFS_ID" != "<YOUR_EFS_FILE_SYSTEM_ID>" ]; then
  mount -t efs -o tls $EFS_ID:/ /mnt/efs/uploads
  echo "$EFS_ID:/ /mnt/efs/uploads efs _netdev,tls 0 0" >> /etc/fstab
fi
chmod 777 /mnt/efs/uploads

# 3. Fetch Initial Application Artifact from S3
DEPLOY_BUCKET="<YOUR_DEPLOY_BUCKET_NAME>"
mkdir -p /opt/nusantaraedu
aws s3 cp s3://$DEPLOY_BUCKET/releases/nusantaraedu-latest.zip /tmp/app.zip
unzip -o /tmp/app.zip -d /opt/nusantaraedu
pip3 install -r /opt/nusantaraedu/requirements.txt

# 4. Configure Systemd Service with RDS Environment Variables
cat <<EOF > /etc/systemd/system/nusantaraedu.service
[Unit]
Description=NusantaraEdu Cloud LMS Gunicorn Daemon
After=network.target

[Service]
User=root
WorkingDirectory=/opt/nusantaraedu
Environment="APP_VERSION=1.0.0"
Environment="EFS_UPLOAD_DIR=/mnt/efs/uploads"
Environment="DB_HOST=<YOUR_RDS_ENDPOINT>"
Environment="DB_PORT=3306"
Environment="DB_NAME=nusantaraedu_db"
Environment="DB_USER=eduadmin"
Environment="DB_PASSWORD=<YOUR_RDS_PASSWORD>"
ExecStart=/usr/local/bin/gunicorn --bind 0.0.0.0:8000 --workers 3 --threads 2 app:app
Restart=always

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable nusantaraedu
systemctl start nusantaraedu
