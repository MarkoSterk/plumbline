# Build a request

Choose **+** next to the tabs for a new request. To begin inside a collection or folder, use **New request** in its menu.

## Method and URL

Choose a method from the list or type any other name. Without `http://` or `https://`, Plumbline uses `http://`, so `localhost:8000/items` is enough for a server on your computer.

When the URL has [variables](variables.md), the line below it shows the URL with their values filled in. It also names the variables that have no value.

**Paste a cURL command** into the URL field and it fills in the whole request. Browsers can copy one from the network tab of their developer tools.

## Query and headers

Both tabs have a table with a name, a value and a note for yourself.

- The checkbox turns a row off without deleting it.
- Several lines of `name: value` or `name=value`, pasted into a field, become several rows.
- The query table and the URL field always show the same parameters. Rows that are turned off are only in the table.

Plumbline adds the usual headers, such as `Content-Type`, by itself. A header that you enter wins. The [Sent tab](responses.md#see-what-was-sent) shows what really went out.

## Body

Choose the kind of body on the **Body** tab:

| Kind | Use it for |
| --- | --- |
| JSON | JSON text. **Format** indents it. |
| Text | Text, XML, HTML, CSV, JavaScript or YAML. The second list sets the content type. |
| Form with files | `multipart/form-data`. Each row is a text or one or more files. |
| URL-encoded form | `application/x-www-form-urlencoded` |
| GraphQL | A query, and its variables as JSON |
| File | One file as the whole body |

Every kind keeps its own content, so you can switch between them without losing anything. Plumbline keeps a copy of the files you choose, so a saved request still works after the original file has moved. A request with its files can have up to 50 MB.

## Options

| Option | What it does |
| --- | --- |
| Follow redirects | Goes to the new address when the server redirects. The *Sent* tab lists each step. |
| Verify TLS certificates | Turn it off for a test server with a certificate of its own. |
| Send and keep cookies | Uses the [cookies](#cookies) that APIs have set. |
| Time limit in seconds | 30 unless you change it. 0 waits as long as it takes. |
| Notes | Anything you want to remember. Imported requests explain their body fields here. |

## Send and cancel

Choose **Send**, or press ++ctrl+enter++. While the request runs, the button becomes **Cancel**.

## Cookies

Cookies that an API sets are sent back to it with later requests, also from other workspaces. Choose **Cookies** to see them, and **Forget all** to start fresh. Plumbline also forgets them when it closes.

## Get the request as code

Choose **Code** to get the request as a cURL command, or as code for Python (httpx) or JavaScript (fetch).

![The dialog with the request as a cURL command](../assets/images/code.png)

!!! warning

    Variables, tokens and passwords are filled in. Take care where you paste the code.
