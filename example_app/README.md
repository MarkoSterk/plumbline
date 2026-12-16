# Example Shop

A small [Patera](https://patera.markosterk.com) API to call from Plumbline. It keeps everything in memory, so a restart brings back the sample data. It uses the packages of the Plumbline project.

```sh
cd example_app
uv run patera dev
```

If it starts as "Plumbline" on port 4780, the terminal already has the settings of Plumbline, and those win over `.env` here. Open a new terminal.

- API: http://localhost:4790
- OpenAPI interface: http://localhost:4790/openapi/docs
- OpenAPI document: http://localhost:4790/openapi/specs.json

To get every request into Plumbline, choose **Import** there and paste the address of the OpenAPI document.

| Group | What it shows |
| --- | --- |
| Products | Filters in the query, JSON bodies, PUT and PATCH, a file upload, DELETE |
| Customers | JSON with a nested object, a conflict (409) for a known email address |
| Orders | JSON with a list, an optional header, status changes that can be refused |
| Feedback | A URL-encoded form |
| Health | A plain GET |

Run the tests in this folder with `uv run patera test`.
