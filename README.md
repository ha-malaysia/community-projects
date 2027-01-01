# Home Assistant Malaysia — Community Projects Directory

The open, community-curated JSON registry of Malaysian Home Assistant integrations, add-ons, dashboard cards, and smart home guides powering **[home-assistant.my/projects.html](https://home-assistant.my/projects.html)**.

## How to Submit a Project

1. Open the **[Submit a Malaysian Project / Integration](https://github.com/ha-malaysia/community-projects/issues/new?template=submit-project.yml)** issue form.
2. Fill in your project name, `https://` repository or guide link, category, short tag, author name, and 1–2 sentence description.
3. Our GitHub Action validates your submission, fetches initial star count (for GitHub repositories), and prepares a **Pull Request** for maintainer review.
4. Once approved and merged into `main`, your project goes live on **[home-assistant.my](https://home-assistant.my/projects.html)** automatically!

## Add the "Featured on Home Assistant Malaysia" Badge to Your README

Once listed, you can showcase the official adaptive light/dark badge in your repository `README.md`:

```html
<a href="https://home-assistant.my/projects.html">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://home-assistant.my/badge/featured-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://home-assistant.my/badge/featured-light.svg">
    <img alt="Featured on Home Assistant Malaysia" src="https://home-assistant.my/badge/featured-light.svg" width="236">
  </picture>
</a>
```

Interactive badge customizer (Pill SVG & Wordmark PNG, Auto / Light / Dark): **[home-assistant.my/projects.html#badge](https://home-assistant.my/projects.html#badge)**.

## `projects.json` Schema

Live raw feed: `https://raw.githubusercontent.com/ha-malaysia/community-projects/main/projects.json`

| Field | Type | Description |
| :--- | :--- | :--- |
| `slug` | `string` | Unique URL-safe identifier (lowercase, digits, hyphens) |
| `name` | `string` | Short display name |
| `category` | `string` | One of `energy`, `climate`, `transport`, `islamic`, `diy` |
| `tag` | `string` | Short 1–2 word badge label |
| `author` | `string` | Author or maintainer credit |
| `description` | `string` | Concise 1–2 sentence summary (max 280 chars) |
| `link` | `string` | Public `https://` repository or guide URL |
| `linkLabel` | `string` | Action label (`GitHub →`, `Learning Guide →`, etc.) |
| `repo` | `string \| null` | `owner/repo` for GitHub repositories, otherwise `null` |
| `stars` | `number \| null` | GitHub star count (synced daily via GitHub Actions) |
| `last_pushed` | `string \| null` | Latest repo push date (`YYYY-MM-DD`) |
| `added_at` | `string` | Date added (`YYYY-MM-DD`) |

## License

MIT License — see [LICENSE](LICENSE).
