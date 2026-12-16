# Tests in code

Use the **Tests** tab when a [check](checks.md) cannot express what you want, for example whether a total adds up. The code runs after every send and in [collection runs](runner.md), as long as **Run after every send** is ticked.

![Test code in JavaScript, and its results next to it](../assets/images/tests.png)

You can write JavaScript or Python:

| | JavaScript | Python |
| --- | --- | --- |
| Works in the installed program | Yes | No, only [from source](../developers/index.md) |
| Runs | In a sandbox without access to the network or your files | As a program on your computer, with your rights |
| Stops after | 10 seconds | 10 seconds |

## Write a test

Give each test a name and put your conditions inside it. Every test is one line in the results.

=== "JavaScript"

    ```js
    test("The order is paid", () => {
      const order = response.json();
      assert.equal(order.state, "paid");
      assert(response.time < 500, "Too slow");
    });
    ```

    `assert(condition, message)` fails when the condition is not true. `assert.equal(actual, expected)` compares two values, also whole objects and lists.

=== "Python"

    ```python
    with test("The order is paid"):
        order = response.json()
        assert order["state"] == "paid"
        assert response.time < 500, "Too slow"
    ```

    Use the usual `assert`. You can import the modules that come with Python.

When a condition fails, the rest of that test is skipped, and the next test runs.

## What you can use

| Name | What it is |
| --- | --- |
| `response.status` | The status, such as `200` |
| `response.reason` | Its text, such as `OK` |
| `response.headers` | `headers.get("content-type")` in JavaScript, `headers["content-type"]` in Python. Upper and lower case don't matter. |
| `response.text` | The body as text |
| `response.json()` | The body, read as JSON |
| `response.time` | The time in milliseconds |
| `response.size` | The size of the body in bytes |
| `response.url` | The address that answered |
| `response.content` | The body as bytes, only in Python |

What you write with `console.log` or `print` appears below the results. Test code does not see your [variables](variables.md), and it cannot change them. Use a [capture](checks.md#capture-values) for that.

## Tests from other people

!!! warning "Python code can do anything that you can"

    It can read and delete your files. Read Python tests that come from someone else before you run them.

For this reason, Python tests that arrive with an import or a shared file are turned off. Read the code, then tick **Run after every send**. JavaScript tests stay on, because they run in the sandbox.

Tests from Postman are not taken over. An import lists the requests that had some.
