"""Génère le hash du mot de passe du maire. Usage : python make_hash.py"""
import getpass, bcrypt
pw = getpass.getpass("Mot de passe du maire (12 caractères ou plus) : ")
if len(pw) < 12:
    raise SystemExit("Trop court : utilisez au moins 12 caractères.")
print("\nMAYOR_PASSWORD_HASH =", '"%s"' % bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode())
