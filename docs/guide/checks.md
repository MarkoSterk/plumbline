# Checks and captured values

## Add a check

A check compares a part of the response with what you expect. Checks need no code and run after every send.

![Three checks on the left, and their results on the right](../assets/images/checks.png)

On the **Checks** tab, choose for each row:

1. **The part of the response**: status, time, size, a header, a JSON value or the body text.
2. **Name or path**, only for a header or a JSON value: the name of the header, or where the value is.
3. **How to compare**, see the table below.
4. **The expected value**. It can contain [variables](variables.md).

The results are on the **Checks** tab of the response. A check that fails shows the value it got.

| Comparison | Passes when the value |
| --- | --- |
| equals, not equals | is the same or not, as text or as a number. `1.0` equals `1`. |
| contains, not contains | has the expected text in it or not. Upper and lower case matter. |
| matches | fits a regular expression (in the notation of Python) |
| less than, greater than | is a smaller or larger number |
| exists, not exists | is there or not |

## Paths to JSON values

Write names with dots between them, and positions in a list in brackets. Counting starts at 0.

```json
{
  "total": 2,
  "items": [
    { "id": 7, "full name": "Oak desk" },
    { "id": 8, "full name": "Reading lamp" }
  ]
}
```

| Path | Value |
| --- | --- |
| `total` | `2` |
| `items[0].id` | `7` |
| `items[1]["full name"]` | `Reading lamp` |
| `items.length` | `2` |

If the response itself is a list, begin with the position: `[0].id`.

## Capture values

A capture copies a part of the response into a variable, so that later requests can use it. Common examples are the token from a login and the id of something you just created.

![A capture that stores the id of a new order](../assets/images/captures.png)

On the **Capture** tab, choose the part of the response as for a check. Then name the variable and choose where to store it: in the selected environment, in the collection or in the globals.

In the picture, *Place an order* stores the `id` of the response as `order_id`. After that, *Get an order* with the URL `{{base_url}}/api/orders/{{order_id}}` fetches exactly that order.

- If the variable exists, its value is replaced. A [secret variable](variables.md#secret-variables) stays secret, so add `token` as a secret variable before you capture it for the first time.
- *Environment* needs a selected environment. Without one, the capture fails.

If checks are not enough, write [tests in code](tests.md).
