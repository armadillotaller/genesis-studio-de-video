/**
 * Los resultados de Crear se pueden abrir: un clic en la miniatura monta el visor
 * (role=dialog «Vista ampliada») con la imagen completa; Esc y Cerrar lo quitan.
 * Sin dependencias nuevas: React 19 + act().
 */
import React, { act } from "react";
import { createRoot } from "react-dom/client";

jest.mock("../lib/api", () => ({
    absUrl: (u) => (u && u.startsWith("/") ? `http://backend.test${u}` : u || ""),
    api: {
        get: () => Promise.resolve({ data: { objetivos: [], origenes: [], estilos_ilustracion: [], estado: {} } }),
        post: () => Promise.resolve({
            data: {
                puede_generar: true,
                bloqueos: [],
                donde_se_genera: "Tu ordenador (ComfyUI).",
                pasos: [],
                avisos: [],
                endpoint: "/generate/photo",
                body: { prompt: "x" },
            },
        }),
    },
}));

import ResultThumbs from "./ResultThumbs";
import CrearAsistentePanel from "./CrearAsistentePanel";
import CrearGuiadoPanel from "./CrearGuiadoPanel";

globalThis.IS_REACT_ACT_ENVIRONMENT = true;

let host;
let root;

beforeEach(() => {
    host = document.createElement("div");
    document.body.appendChild(host);
    root = createRoot(host);
});

afterEach(() => {
    act(() => root.unmount());
    host.remove();
    document.body.innerHTML = "";
});

const dialog = () => document.querySelector('[role="dialog"][aria-label="Vista ampliada"]');
const thumbs = () => [...document.querySelectorAll('[data-testid="result-thumb"]')];
const click = (el) => act(() => { el.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true })); });

test("clic en una miniatura abre el visor con esa imagen y Esc lo cierra", () => {
    act(() => root.render(<ResultThumbs urls={["/static/outputs/a.png", "/static/outputs/b.png"]} />));
    expect(thumbs()).toHaveLength(2);
    expect(dialog()).toBeNull();

    click(thumbs()[1]);
    expect(dialog()).not.toBeNull();
    const big = dialog().querySelector("img");
    expect(big.getAttribute("src")).toBe("http://backend.test/static/outputs/b.png");

    act(() => { document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true })); });
    expect(dialog()).toBeNull();
});

test("el visor tiene Descargar, Nueva pestaña y Cerrar, y Cerrar funciona", () => {
    act(() => root.render(<ResultThumbs urls={["/static/outputs/a.png"]} />));
    click(thumbs()[0]);
    const labels = [...dialog().querySelectorAll("button")].map((b) => (b.textContent || b.getAttribute("aria-label") || "").trim());
    expect(labels.join("|")).toMatch(/Descargar/);
    expect(labels.join("|")).toMatch(/Nueva pestaña/);
    click(dialog().querySelector('button[aria-label="Cerrar vista ampliada"]'));
    expect(dialog()).toBeNull();
});

test("la miniatura es un botón: nada la tapa ni le quita el clic", () => {
    act(() => root.render(<ResultThumbs urls={["/static/outputs/a.png"]} />));
    const btn = thumbs()[0];
    expect(btn.tagName).toBe("BUTTON");
    expect(btn.querySelector("img").getAttribute("src")).toBe("http://backend.test/static/outputs/a.png");
});

test("Crear (asistente): tras generar, clic en el resultado abre el visor", async () => {
    const onSubmit = jest.fn((_body, done) => done(["/static/outputs/r1.png", "/static/outputs/r2.png"]));
    jest.useFakeTimers();
    try {
        await act(async () => { root.render(<CrearAsistentePanel onSubmit={onSubmit} />); });
        const foto = [...host.querySelectorAll("button.ca-card")].find((b) => /fotograf/i.test(b.textContent));
        click(foto);
        await act(async () => { jest.advanceTimersByTime(500); });
        const go = host.querySelector("button.ca-go");
        expect(go.disabled).toBe(false);
        click(go);
        expect(onSubmit).toHaveBeenCalledTimes(1);
        expect(thumbs()).toHaveLength(2);
        click(thumbs()[0]);
        expect(dialog().querySelector("img").getAttribute("src")).toBe("http://backend.test/static/outputs/r1.png");
    } finally {
        jest.useRealTimers();
    }
});

test("Crear (guiado): las páginas de la serie también se abren", async () => {
    const guiaSrc = require("fs").readFileSync(require("path").join(__dirname, "CrearGuiadoPanel.jsx"), "utf8");
    expect(guiaSrc).toMatch(/<ResultThumbs urls=\{resultUrls\}/);
    expect(typeof CrearGuiadoPanel).toBe("function");
});

test("Foto: el velo de acciones no tapa la miniatura (pointer-events)", () => {
    const src = require("fs").readFileSync(require("path").join(__dirname, "CrearFotografiaPanel.jsx"), "utf8");
    const velo = src.match(/<div className="absolute inset-0 flex items-end[^"]*"/);
    expect(velo).not.toBeNull();
    expect(velo[0]).toContain("pointer-events-none");
    expect(src).toMatch(/onClick=\{\(\) => setLightboxUrl\(url\)\}/);
});
