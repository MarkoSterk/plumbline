# Send your first request

This page takes you from an empty window to a saved request. It uses [JSONPlaceholder](https://jsonplaceholder.typicode.com), a free API on the internet with made-up data. An API of your own works just as well.

## Send it

1. Click the URL field and enter `https://jsonplaceholder.typicode.com/todos/1`.
2. Press ++enter++ or choose **Send**.

![The answer of the API, shown as a tree next to the request](../assets/images/first-request.png)

The window now shows:

- **On the left of the line, your request.** The tabs *Query*, *Headers*, *Credentials*, *Body* and so on hold its parts.
- **On the right of the line, the response.** At the top are the status, the time, the size and the HTTP version, and below them the body.
- **On the line itself, where the time went**: connecting, setting up the secure connection (TLS), sending, waiting for the server, and reading the answer.

## Change it

Add a query parameter: open the **Query** tab and enter `userId` as the name and `1` as the value. The URL field changes with it. You can also type `?userId=1` into the URL, and the row appears in the table.

Change the URL to `https://jsonplaceholder.typicode.com/todos?userId=1` and send again to get a list.

## Save it

1. Press ++ctrl+s++ or choose **Save**.
2. Enter a name. Under **In**, choose *New collection…* and name the collection.
3. Choose **Save** in the dialog.

The request is now in the sidebar, under **Collections**. A dot on a tab tells you that it has changes you have not saved. Plumbline keeps open tabs and their unsaved changes when you close the window.

## Next steps

- [Import all requests of an API](openapi.md) instead of typing them
- [Use variables](variables.md) for what changes between servers
- [Add checks](checks.md) to see at once whether an answer is right
