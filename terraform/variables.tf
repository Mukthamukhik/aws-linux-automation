variable "region" {
  description = "AWS region to deploy into"
  type        = string
  default     = "us-east-1"
}

variable "project_name" {
  description = "Short name used to name and tag resources"
  type        = string
  default     = "linux-automation"
}

variable "instance_type" {
  description = "EC2 instance size (t3.micro is small and cheap)"
  type        = string
  default     = "t3.micro"
}

variable "key_name" {
  description = "Name of an EC2 key pair that already exists in your AWS account"
  type        = string
}

variable "my_ip_cidr" {
  description = "Your public IP in CIDR form, for example 203.0.113.5/32. Only this IP can use SSH."
  type        = string
}

variable "alert_email" {
  description = "Email address that receives CloudWatch alarm notifications"
  type        = string
}
