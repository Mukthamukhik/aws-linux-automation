output "public_ip" {
  description = "Public IP address of the server"
  value       = aws_instance.web.public_ip
}

output "website_url" {
  description = "Open this in a browser after running Ansible"
  value       = "http://${aws_instance.web.public_ip}"
}

output "ansible_inventory_line" {
  description = "Paste this line under [web] in ansible/inventory.ini"
  value       = "${aws_instance.web.public_ip} ansible_user=ec2-user ansible_ssh_private_key_file=~/${var.key_name}.pem"
}
