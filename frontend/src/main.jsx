import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "@fontsource-variable/figtree"; // the font
import "./styles.css";

// Put our page inside the empty <div id="root"> in index.html
createRoot(document.getElementById("root")).render(<App />);
