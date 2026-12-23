"""What each tool is allowed to do. Edit this file to change the rules."""
# Tools that can send data out or change things
RISKY_TOOLS = {"send_email", "http_post", "run_shell", "delete_file"}
# Destinations that are trusted
ALLOWED_DOMAINS = {"mycompany.com"}
