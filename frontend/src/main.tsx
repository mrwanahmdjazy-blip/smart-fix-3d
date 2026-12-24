import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { I18nProvider } from "./i18n";
import "./styles.css";

// Block copying/cutting outside input fields; text inside inputs, textareas and
// contenteditable elements stays fully copyable.
const EDITABLE_SELECTOR = 'input, textarea, [contenteditable="true"], [contenteditable=""], [contenteditable="plaintext-only"]';

function isEditableNode(node: Node | null): boolean {
  const element = node instanceof Element ? node : node?.parentElement ?? null;
  return Boolean(element?.closest(EDITABLE_SELECTOR));
}

function isEditableCopy(event: ClipboardEvent): boolean {
  const selection = window.getSelection();
  if (selection && selection.rangeCount > 0 && !selection.isCollapsed) {
    return isEditableNode(selection.getRangeAt(0).commonAncestorContainer);
  }
  return event.target instanceof Node && isEditableNode(event.target);
}

for (const type of ["copy", "cut"] as const) {
  document.addEventListener(type, (event) => {
    if (!isEditableCopy(event)) event.preventDefault();
  });
}

// Works both at the domain root and under a sub-path (for example GitHub Pages /smart-fix-3d/).
const routerBasename = import.meta.env.BASE_URL.replace(/\/$/, "");

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter basename={routerBasename}>
      <I18nProvider>
        <App />
      </I18nProvider>
    </BrowserRouter>
  </React.StrictMode>,
);
