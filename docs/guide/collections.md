# Collections and folders

A collection keeps requests together that belong to the same API or task. It can also hold credentials and variables that its requests share.

Choose **+** next to *Filter requests* to create one, or create it while you save a request.

## The menu of an item

Choose **⋯** or right-click an item in the sidebar to see what you can do with it.

![The menu of a collection](../assets/images/collection-menu.png){ width="560" }

| Entry | For | What it does |
| --- | --- | --- |
| New request, New folder | Collections, folders | Adds an item inside |
| Run | Collections, folders | Sends all requests, see [Run a collection](runner.md) |
| Credentials, variables, name | Collections | Opens the settings of the collection. Folders have *Credentials and name*. |
| Duplicate | Collections, requests | Makes a copy |
| Export | Collections | Saves it [in the Postman format](import-export.md) |
| Move | Folders, requests | Puts it into another folder or collection |
| Move to workspace | Collections | Appears when you have [several workspaces](workspaces.md) |
| Delete | All | Deletes the item and everything in it. This cannot be undone. |

## Keep things in order

- Drag a request or folder to another place. Drop it on a request to put it in front of that one, or on a folder or collection to put it inside.
- The order matters when you [run the collection](runner.md): requests are sent from top to bottom.
- Type into **Filter requests** to find a request by its name, method or URL.
- To rename a request, open it and click its name above the URL.
