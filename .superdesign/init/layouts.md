# Shared layouts

## `templates/base.html`

Common HTML document, responsive viewport metadata, PWA metadata, Bricolage Grotesque, stylesheet, HTMX and local behavior script.

```django
{% load static %}
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="theme-color" content="#0F3D33">
  <link rel="manifest" href="{% static 'site.webmanifest' %}">
  <meta name="apple-mobile-web-app-capable" content="yes">
  <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
  <link rel="apple-touch-icon" href="{% static 'icons/borrow-in-10.svg' %}">
  <title>{% block title %}Borrow in 10{% endblock %}</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,600;12..96,800&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{% static 'css/app.css' %}">
  <script src="https://unpkg.com/htmx.org@2.0.8/dist/htmx.min.js" defer></script>
  <script src="{% static 'js/app.js' %}" defer></script>
</head>
<body>{% block body %}{% endblock %}</body>
</html>
```

The signed in template uses a deep-green brand masthead and a single-column page layout. The app has no sidebar; navigation is currently in-page via the shelf anchor and sections.
