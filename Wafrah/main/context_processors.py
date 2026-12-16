# Allowed theme values
THEMES = ("light", "dark")


# Theme from cookie (validated)
def theme(request):
    value = request.COOKIES.get("mode", "light")
    return {"theme": value if value in THEMES else "light"}