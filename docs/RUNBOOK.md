# Runbook: Linux Web Server Alerts

Use this when you get a CloudWatch alarm email or see a WARN or CRIT line in the health check log.

**Server:** one Amazon Linux 2023 EC2 instance running nginx.
**Health check log:** `/var/log/healthcheck.log` (one JSON line every 5 minutes).
**Alerts go to:** the email set in `terraform.tfvars`.

## Quick first steps (for any alert)
1. Read the alarm email. Note the alarm name and the time.
2. Log in: `ssh -i ~/<your-key>.pem ec2-user@<public-ip>`
3. Look at the last health check lines: `tail -n 5 /var/log/healthcheck.log`
4. Follow the section below that matches the alarm.

## Alarm: `linux-automation-high-cpu` (CPU above 70% for 10 minutes)
**Meaning:** something is using most of the processor.

1. Find the busy process: `top` (press `q` to quit) or `ps aux --sort=-%cpu | head`
2. Decide:
   - A test or runaway process you started (for example `yes`): stop it with `kill <PID>` or `pkill yes`.
   - nginx or an unknown process: check logs with `sudo journalctl -u nginx --since "30 min ago"`
3. Confirm recovery: wait 10 to 15 minutes. You should receive an "OK" email.
4. **Escalate** if CPU stays high and you cannot find the cause, or the process is unknown. Share the `top` output and the time the alarm started.

## Alarm: `linux-automation-status-check-failed`
**Meaning:** AWS cannot reach the instance or the instance has a hardware or system problem.

1. In the AWS console go to EC2, Instances, select the server, open the **Status checks** tab.
2. Try to log in with SSH. If it works, look at `dmesg | tail -n 30` and `df -h` (a full disk is a common cause).
3. If you cannot log in: choose **Instance state, Reboot instance**. Wait 3 minutes.
4. If the check still fails after a reboot: choose **Stop** then **Start** (this moves it to new hardware). The public IP will change, so update `ansible/inventory.ini`.
5. **Escalate** if it fails again after a stop and start.

## Health check status: `"nginx": "down"` (status CRIT)
**Meaning:** the web server is not running.

1. Check it: `sudo systemctl status nginx`
2. Read the error: `sudo journalctl -u nginx -n 30 --no-pager`
3. Start it: `sudo systemctl start nginx`
4. Test the config if it will not start: `sudo nginx -t`
5. Confirm: `curl -s -o /dev/null -w "%{http_code}\n" http://localhost` (should print `200`)
6. Wait for the next health check line (up to 5 minutes) and confirm `"status": "OK"`.
7. If the problem came from a bad change, re-run the Ansible playbook to put the server back to the known good state: `ansible-playbook playbook.yml`

## Health check status: disk or memory WARN or CRIT
- Disk: `df -h` then `sudo du -xh / --max-depth=2 2>/dev/null | sort -h | tail -n 15` to find large folders. Old logs are a common cause.
- Memory: `free -m` and `ps aux --sort=-%mem | head`

## After the incident
Write 3 lines: what happened, what fixed it, what would stop it happening again.
