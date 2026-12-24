# Merrow templates

The built-in templates for [Merrow](https://merrow.thoughtasylum.com), a Mac editor for Mermaid diagrams. Merrow comes with a copy of them, and can download newer ones from Settings > General.

You can use, change and share them: they are under the [MIT licence](LICENSE).

## A template

Each template is two files in `templates/` with the same name:

- `flowchart-basic.mermaid`: the diagram.
- `flowchart-basic.json`: its `id` (the same as the file name), `title`, `description` and `tags`.

Merrow works out the diagram type from the diagram.

## Checking

`./build-index.py` checks every template and draws each one with the `merrow` command. Give it a file name to also write the index that Merrow reads.
