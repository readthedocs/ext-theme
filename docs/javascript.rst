JavaScript
==========

There are some new patterns and conventions that you will find used throughout
the sources here.

- Try not to write JS first. If you are trying to do something with JS code,
  there is a good chance the FomanticUI component already does what you want
  natively.
- If you need JS for a dynamic view, it should be encapsulated in a web
  component, and should not be native jQuery or a one-off ``<script>`` in a
  template.

Here are a few places you probably want to understand more about our JS:

:func:`~application.plugins.configure_semanticui_elements`
    You'll see this used a lot. Templates configure FomanticUI modules with a
    ``data-semanticui-<module>`` attribute.

:func:`~application.actions.add_click_actions`
    Common click actions, like showing a modal, that don't need a web
    component of their own.

Standards
---------

Modern JavaScript code patterns are required. This means ES6 patterns for object
and class structure, variable scoping, and module reuse.

JavaScript should be maintained inside the JavaScript source library, and not
maintained inside ``<script>`` tags inside templates. Code should have unit
tests written where possible.

Code must be automatically formatted by Prettier to pass CI.

Dependencies
------------

Lit
   Web components are written with Lit. Most components render into the light
   DOM, using :js:class:`LightDOMElement`, so FomanticUI styles apply inside
   them.

   Many components wrap markup rendered by the Django templates and enhance
   it, instead of rendering all of their markup in JavaScript. This keeps
   translations and URLs in the templates.

Tools used
----------

Webpack
   Creates the web bundles containing our dashboard JavaScript code and
   dependencies. Large dependencies are separated into their own bundle, and
   infrequently used dependencies are used through Webpack dynamic imports.

   Webpack uses Babel for ES5 transpilation, but eventually this can be removed
   in favor of a pure ES6 build.

Prettier
   JavaScript code and some data files are automatically formatted using
   Prettier. The default configuration is used.


Writing a web component
-----------------------

Add the component to a module under ``src/js/``, and make sure that module is
imported into the application at ``src/js/application/index.js``. Defining the
element with ``customElements.define()`` makes it available to all templates.

Then wrap the template markup with the new element:

.. code:: html

   <readthedocs-filter-form>
     <form>...</form>
   </readthedocs-filter-form>

The element finds the parts of the markup it uses with
``querySelector()``, and template configuration like URLs is passed in using
element attributes.

Other resources
---------------

:doc:`api/js/webcomponents`
   API reference for existing web components

:doc:`resources`
 Resources on learning modern JavaScript
