// Synthetic content script fixture, not installed into any real browser.
var extensionMessage = "Hello from an isolated realm";
document.getElementById("out").textContent = extensionMessage;
