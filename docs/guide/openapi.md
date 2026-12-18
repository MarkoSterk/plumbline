# Import an API from OpenAPI

Many APIs describe themselves in an OpenAPI document. Plumbline turns it into ready requests.

1. Choose **Import** at the top of the sidebar.
2. Paste the URL of the document. You can also choose or drop the file, or paste its contents.
3. Choose **Import**.

![The Import dialog with the URL of an OpenAPI document](../assets/images/import.png)

The document can be **JSON** or **YAML**, and must be of **OpenAPI version 3**. Swagger 2 documents cannot be read. Look for a link to a file such as `openapi.json` or `openapi.yaml` in the documentation of the API.

For an application made with [Patera](https://patera.markosterk.com), the address alone is enough, for example `http://localhost:4790`.

## What you get

- **A collection for each group** of the API. Requests without a group go into a collection with the name of the API.
- **Requests with example values.** They come from the document, or else fit the type of the field.
- **Optional query parameters and headers**, turned off. Tick the ones you need.
- **An explanation of the body fields**, in the notes on the *Options* tab.

## Variables

The address of the server is the variable `base_url` in each collection. To send all requests to another server, add `base_url` to an [environment](variables.md#environments) and select it. It wins over all the collections at once.

Parts of the path, such as `{{product_id}}`, are variables of the collection too.

If the API asks for credentials, the requests use variables such as `{{token}}`, `{{username}}` and `{{password}}`, or `{{api_key}}`. A message after the import names them. Add them to your environment as [secret variables](variables.md#secret-variables).

## When the API changes

Import the document again. This adds new collections and leaves your existing ones as they are, with everything you changed in them. Delete the old ones when you no longer need them.
