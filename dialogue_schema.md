# Dialogue Studio JSON schema (`dialogue-studio/1`)

A scene is one JSON object. Everything is plain data, so it diffs cleanly in Git.

```json
{
  "schema": "dialogue-studio/1",
  "name": "RPG Shopkeeper",
  "start": "greet",
  "flags": { "gold": 30, "met_shopkeeper": false },
  "nodes": [ ... ]
}
```

| Field | Type | Meaning |
| :--- | :--- | :--- |
| `schema` | string | Always `dialogue-studio/1` |
| `start` | string | Id of the first node |
| `flags` | object | Flag name to default value. A value is a `bool` or an `int` (never a float or string) |
| `nodes` | array | List of nodes. Every node has a unique string `id` and a `type` |

## Node types

| `type` | Fields | Next step |
| :--- | :--- | :--- |
| `say` | `speaker`, `portrait` (`neutral`, `happy`, `angry`, `sad`, `smug`, `surprised`), `text` | `next` |
| `choice` | `speaker`, `text` (prompt), `choices`: list of `{ "text", "next", "require"? }` | the chosen option's `next` |
| `condition` | `flag`, `op` (`==`, `!=`, `>`, `>=`, `<`, `<=`), `value` | `then` or `else` |
| `set` | `flag`, `op` (`set` or `add`), `value` | `next` |
| `event` | `name`, `args` (object) | `next` |
| `end` | none | the dialogue finishes |

`require` on a choice option hides that option unless `{ "flag", "op", "value" }` is true for the current flags.
Bool flags only support `==` and `!=`; `add` needs an int flag; the value type must match the flag's declared type.
Editor-only layout is stored in an optional `ui` object (`x`, `y`) on each node and is ignored by every runtime.

## What the linter checks

`MISSING_START`, `START_NOT_FOUND`, `DUPLICATE_ID`, `BAD_NODE_TYPE`, `BROKEN_REF`, `DEAD_END`, `ORPHAN_CHOICE`,
`UNDEFINED_FLAG`, `FLAG_TYPE_MISMATCH`, `BAD_OPERATOR`, `EMPTY_EVENT_NAME` (errors) and `UNREACHABLE_NODE`,
`INFINITE_LOOP`, `EMPTY_TEXT`, `UNUSED_FLAG` (warnings). The linter is static: it cannot know whether every option of a
choice is hidden at runtime by flag requirements, so keep at least one option without a `require`.
