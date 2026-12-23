// A button that stops the moving picture. It stands still from the start for those who ask for less motion.
const running = document.getElementById("running");
const button = document.createElement("button");
button.type = "button";
button.className = "copy";
function show() { button.textContent = running.animationsPaused() ? "Play" : "Pause"; }
button.onclick = () => {
  if (running.animationsPaused()) running.unpauseAnimations(); else running.pauseAnimations();
  show();
};
if (matchMedia("(prefers-reduced-motion: reduce)").matches) running.pauseAnimations();
show();
running.after(button);
