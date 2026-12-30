import { createRoot } from "react-dom/client";
import App from "./App.jsx";

// Put our page inside the empty <div id="root"> in index.html
createRoot(document.getElementById("root")).render(<App />);
