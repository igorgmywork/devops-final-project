########################################
# Provider and region
########################################
provider "aws" {
  region = "us-east-1" # change if needed
}

########################################
# SSH key (Terraform-generated for lab)
########################################
resource "tls_private_key" "ssh" {
  algorithm = "RSA"
  rsa_bits  = 4096
}

resource "aws_key_pair" "project_key" {
  key_name   = "project-key"
  public_key = tls_private_key.ssh.public_key_openssh
}

########################################
# Networking: default VPC + a default public subnet
########################################
data "aws_vpc" "default" {
  default = true
}

data "aws_subnets" "default_public" {
  filter {
    name   = "vpc-id"
    values = [data.aws_vpc.default.id]
  }
  filter {
    name   = "default-for-az"
    values = ["true"]
  }
}

########################################
# Security Group (nested blocks; provider v5)
########################################
resource "aws_security_group" "allow_ssh_app" {
  name        = "allow_ssh_app"
  description = "Allow SSH (22) and app port (5001)"
  vpc_id      = data.aws_vpc.default.id

  ingress {
    description      = "SSH"
    from_port        = 22
    to_port          = 22
    protocol         = "tcp"
    cidr_blocks      = ["0.0.0.0/0"]
    ipv6_cidr_blocks = []
  }

  ingress {
    description      = "App port"
    from_port        = 5001
    to_port          = 5001
    protocol         = "tcp"
    cidr_blocks      = ["0.0.0.0/0"]
    ipv6_cidr_blocks = []
  }

  egress {
    from_port        = 0
    to_port          = 0
    protocol         = "-1"
    cidr_blocks      = ["0.0.0.0/0"]
    ipv6_cidr_blocks = ["::/0"]
  }

  tags = { Name = "allow_ssh_app" }
}

########################################
# AMI: latest Amazon Linux 2 for region
########################################
data "aws_ami" "amzn2" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["amzn2-ami-hvm-*-x86_64-gp2"]
  }
}

########################################
# EC2 instance
########################################
resource "aws_instance" "flask_ec2" {
  ami                         = data.aws_ami.amzn2.id
  instance_type               = "t3.medium"
  vpc_security_group_ids      = [aws_security_group.allow_ssh_app.id]
  key_name                    = aws_key_pair.project_key.key_name
  associate_public_ip_address = true

  tags = { Name = "Flask-DevOps-Instance" }
}
