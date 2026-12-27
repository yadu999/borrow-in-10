# Borrow in 10 UI components

Framework: Django templates with HTMX fragments; no JS component framework. Styling is plain CSS in `static/css/app.css`. Icons are inline SVG.

## Shared brand header

The same wordmark is used on the join and signed in home screens. Current source is in `templates/community/home.html` and `templates/community/join.html`.

```html
<a class="wordmark" href="{% url 'home' %}">
  <span class="brand-mark" aria-hidden="true">
    <svg viewBox="0 0 32 32" fill="none">
      <path d="M6 15.5 16 7l10 8.5v10H6v-10Z" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/>
      <path d="M12 25v-7h8v7" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/>
    </svg>
  </span>
  <span>borrow in <b>10</b></span>
</a>
```

## Item listing row

Source: `templates/community/home.html`. A lender's item title, category, optional description, name and request action appear in this row.

```html
<article class="item-row">
  <span class="item-glyph" aria-hidden="true">
    <svg viewBox="0 0 24 24" fill="none"><path d="M4 20h16M6 17V9l6-5 6 5v8M9 17v-5h6v5" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/></svg>
  </span>
  <div class="item-copy"><h3>{{ item.name }}</h3><p>{{ item.category }} · {{ item.owner.display_name }}</p></div>
  <form method="post" action="{% url 'create_request' item.id %}">
    {% csrf_token %}<button class="request-button" type="submit">Ask</button>
  </form>
</article>
```

## Request status row

Source: `templates/community/request_status.html`. Pending requests show the signature circular countdown and refresh with HTMX. Accepted requests show flat numbers and the next action.

```html
<article class="request-card" id="request-{{ loan.id }}"
  {% if loan.status == "pending" %}hx-get="{% url 'request_status' loan.id %}" hx-trigger="every 5s" hx-swap="outerHTML"{% endif %}>
  <div class="request-card-main">
    <div class="request-item-name">{{ loan.item.name }}</div>
    {% if loan.status == "pending" %}
      <p>Waiting for {{ loan.lender.display_name }} to reply.</p>
      <div class="countdown-wrap" data-countdown data-deadline="{{ loan.expires_at|date:'c' }}">
        <svg class="countdown-ring" viewBox="0 0 100 100" role="img" aria-label="Time left for a neighbour to reply">
          <circle class="ring-track" cx="50" cy="50" r="43"/><circle class="ring-progress" cx="50" cy="50" r="43"/>
          <text class="ring-time" x="50" y="51" text-anchor="middle">10:00</text>
          <text class="ring-caption" x="50" y="66" text-anchor="middle">MINUTES</text>
        </svg>
        <span class="countdown-label">A neighbour has 10 minutes to reply</span>
      </div>
    {% endif %}
  </div>
</article>
```

## Form and button primitives

Labels sit above rounded input fields. Primary actions are dark green, 52px tall and 20px radius. Secondary actions use mint. Focus rings are amber.
