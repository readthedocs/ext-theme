Templates
=========

Templates are found in the ``readthedocsext.theme`` Django application in this
package. These templates are put at the beginning of the template load order
when you enable the theme on your local instance.

Email templates
---------------

The email layout, ``core/email/base.html``, is generated from ``src/email/base.mjml``.
Edit the MJML source, run ``npm run build:email``, and commit both files.

To show a button after the content, pass ``action_url`` and ``action_label`` in the template context.
Override the ``action`` block with nothing to remove it.

To highlight a message, like a build error, pass ``callout_header`` and ``callout_body``.
It shows in a gray box between the content and the button.

Put content that goes below the button in the ``content-after`` block.


Standards
---------

Templates
~~~~~~~~~

A few of the conventions used in templates are:

- Inline and per-template JavaScript were both dropped. This is partly to avoid
  inline JavaScript and newer CSP rules, but also to avoid squirelling untested
  JavaScript away inside HTML sources.
- Templates use a singular base view for all CRUD listing interfaces, avoiding
  conflicting listing UI patterns.
- All UI is constructed using native SemanticUI components.
  This removes almost all need for custom CSS and custom JS driving dynamic elements.
  SemenaticUI/FomanticUI usage is covered in :doc:`stylesheets`.
- Most of the heavy lifting in the template is still done with Django template code.
- In places where views are interactive and more dynamic, web components wrap
  the template code and glue some amount of JavaScript to it.
- FomanticUI components are configured inside HTML in the templates, using
  ``data-semanticui-<module>`` attributes, see
  :func:`~application.plugins.configure_semanticui_elements`.
- You will see element attributes in places where we pass Django URLs or
  translations through to our JS.

.. _FomanticUI documentation: https://fomantic-ui.com/

Python
~~~~~~

A modern Python is required. The application uses 3.10 currently. Code is
formatted automatically using Black.

HTML
~~~~

We aren't strict about HTML, but a few rules to guide HTML authoring are:

- Element classes and styles should always rely on FomanticUI native elements.
- Elements do not use inline styles defined in tags.
- When in doubt, use a ``<div>`` for the element.
  Most FUI components/elements can be constructed on any valid HTML tag.
- Don't use extra elements like ``<br />`` to fix spacing issues.
  You likely want multiple paragraphs, ``class="ui padded segment"``, or something similar instead.

.. _js-json-config:

Making template changes
-----------------------

Creating new model listing views
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

One of the main goals of this project was to reign in all of the various
patterns we've used for model listing and creation views. We've accumulated
various permutations of listing views, with and without creation/deletion forms
in the same view, and with and without metadata or actions on each table row.

The new model listing pattern:

- Uses a single line for each row, but cells in the row have a header above the
  cell value
- Includes a spot on the left for an icon or image
- Includes a spot on the right for action buttons
- Uses two columns on each row for additional metadata
- Is viewport fluid, and at least wraps at tablet and phone viewport sizes
- Uses a modal for confirming deletion. Previously, only some views had a
  confirmation view and it was always a separate page load
- :ref:`Shows helpful placeholder content <api-template-list-placeholder>`
  when there is nothing to list.

You will find several parts when working with new or existing model listing pages:

Model listing template
   This is the template file that is normally rendered by the listing view.
   You'll find these to be mostly skeleton templates which only serve to include
   the listing _partial_ template.

   An example of this template would be ``projects/domain_list.html``.

Listing partial template
   These templates extend the base listing template to provide a common
   interface for _all_ listing pages. Most newer views easily fit in this
   pattern, but some of our older views had some differences like including a
   creation form inside the listing view.

   An example of this template would be ``projects/partials/project_list.html``.

Common base listing template
   The base template sets up the table and table rows, with blocks for
   empty listing placeholder content, row action buttons, row header, row
   metadata, etc.

   For a full listing and description of the blocks in the base template,
   review :ref:`the API reference <api-template-crud-list>`.

Configuring web components with application data
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Because of growing concerns with CSP, we avoid inline scripts entirely. However,
with an application that is split between backend Python and frontend code we do
need to pass some information between the two. The API is used whenever we can,
but it also has it's own limitations.

Templates pass configuration to web components with element attributes:

.. code:: html

    <readthedocs-version-search url="{% url "projects-versions-list" project.slug %}"
                                no-results="{% trans "No matching versions found" %}">
      ...
    </readthedocs-version-search>

This keeps URL rendering in the HTML template, it keeps translation strings
almost entirely in the HTML template, and avoids having to do nonces/etc to
allow secure inline JS.
