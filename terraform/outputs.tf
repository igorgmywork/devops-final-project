output "ec2_public_ip" {
  value = aws_instance.flask_ec2.public_ip
}

output "private_key_pem" {
  value     = tls_private_key.ssh.private_key_pem
  sensitive = true
}
