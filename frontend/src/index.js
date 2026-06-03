import React from "react";
import ReactDOM from "react-dom/client";
import { applyDocumentTheme, readStoredTheme } from "@/lib/themeBootstrap";
import "@/index.css";
import "@/components/studio/studio.css";
import "@/genesis-unified.css";
import App from "@/App";

applyDocumentTheme(readStoredTheme());

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
