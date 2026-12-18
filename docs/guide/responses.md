# Read the response

Above the response are the status, the time it took, the size of the body and the HTTP version.

## Ways to look at the body

The list above the body offers the views that fit the response.

| View | What it shows |
| --- | --- |
| Tree | JSON or XML as a tree that opens and closes. This is the first view for both. |
| Pretty | JSON, indented and coloured |
| Raw | The text exactly as it arrived |
| Preview | An image, or an HTML page |

**Copy** puts the whole body on the clipboard, and **Save** stores it as a file. Use **Save** for binary data such as a PDF.

The preview of an HTML page runs no scripts. Pictures and styles with a relative address are missing, because the preview cannot load them from the API.

## Work with the tree

![The tree view, with a search for the word lamp](../assets/images/tree.png)

- Click a line to open or close it.
- The box next to **Find** opens or closes all lines. Ticked, it reads **Expand all** and every line is open; unticked, it reads **Collapse all** and only the top level shows. Plumbline remembers the choice, and each new response opens that way.
- Right-click a line to copy its value or name, or to open or close everything inside it.
- The arrow keys work too, see [keyboard shortcuts](shortcuts.md#in-the-tree).

## Find text

Type into **Find**. Press ++enter++ for the next match and ++shift+enter++ for the previous one. In the tree, the search also finds what is inside closed lines, and opens them.

## Headers and checks

**Headers** lists the headers of the response. **Checks** appears when the request has [checks](checks.md), [tests](tests.md) or captured values, and shows how many passed.

## See what was sent

**Sent** shows the request as it went out: the URL with all variables filled in, every header, and the body. It also lists the redirects. Look here first when an API does not answer as you expect.

## When there is no response

If the server cannot be reached, Plumbline says why, for example that nothing listens at that address or that the certificate is not valid. [Troubleshooting](troubleshooting.md) has the common cases.

## Large responses

Plumbline reads up to 20 MB of a response and says so when there was more. For bodies of several megabytes, stay with *Tree* or *Raw*: *Pretty* can block the window for a while.
