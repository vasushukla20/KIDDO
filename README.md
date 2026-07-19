# KIDDO

A colorful Flask + MySQL learning website for children aged 3–4.

## Main features

- Parent registration using mobile number and passcode
- Passcode stored as a secure hash
- Child learning dashboard
- Alphabet, numbers, colors, shapes and candy-counting activities
- Browser speech and simple generated music tones
- Progress saved in MySQL
- Responsive design for laptop, tablet and mobile

## Setup

1. Install Python 3.
2. Install MySQL Server.
3. Run `schema.sql` in MySQL.
4. Open a terminal in the project folder.
5. Install packages:

```bash
pip install -r requirements.txt
```

6. Set MySQL environment variables if required:

Windows PowerShell:

```powershell
$env:DB_HOST="localhost"
$env:DB_USER="root"
$env:DB_PASSWORD="your_mysql_password"
$env:DB_NAME="kiddo_learning"
$env:SECRET_KEY="replace-with-a-long-random-secret"
```

7. Start the website:

```bash
python app.py
```

8. Open:

```text
http://127.0.0.1:5000
```

## Privacy and safety notes

Because the intended users are very young children:

- Require parental consent before account creation.
- Collect the minimum parent information needed.
- Do not collect the child's phone number, address, school, voice recording or exact location.
- Add a privacy policy before public deployment.
- Use HTTPS in production.
- Add OTP verification before treating a phone number as verified.
- Do not store passcodes as plain text.
- Add rate limiting and account recovery before launch.
- Avoid advertisements and external tracking in the child area.
