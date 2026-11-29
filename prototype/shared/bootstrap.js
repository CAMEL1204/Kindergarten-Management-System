
"use strict";

// The original standalone prototype is still available when opening the HTML directly.
const script = document.createElement("script");
script.src = location.protocol === "file:" ? "app.js" : "../shared/api-ui.js";
document.head.append(script);
