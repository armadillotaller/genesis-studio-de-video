import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;
export const STATIC_BASE = BACKEND_URL;

export const api = axios.create({ baseURL: API });

export function absUrl(maybe) {
    if (!maybe) return "";
    if (maybe.startsWith("http://") || maybe.startsWith("https://")) return maybe;
    if (maybe.startsWith("/static/")) return `${STATIC_BASE}${maybe}`;
    return maybe;
}
