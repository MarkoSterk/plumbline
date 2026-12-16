# History

Plumbline remembers the requests you send, also those you never saved and those from [collection runs](runner.md). Open **History** in the sidebar.

![The history in the sidebar, with one entry opened](../assets/images/history.png)

- Click an entry to open it in a new tab, with the request and the response of that time. You can change it, send it again or save it.
- Type into **Find a URL** to search.
- **×** deletes one entry, and **Clear** deletes all entries of the workspace. Your saved requests stay.

Each workspace has its own history with the latest 500 entries. Of very long responses, only the first part is kept. Both limits can be [changed in the settings](settings.md).

## Credentials in the history

The history hides the values of credential headers and of captured variables. It does keep the request the way you wrote it. A token that you typed directly into the request is therefore in the history as well, and so is one in a header of your own, such as `X-Api-Key`. With a [secret variable](variables.md#secret-variables) as the credentials, only its name is kept.
