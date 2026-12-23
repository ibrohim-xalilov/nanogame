// A button that copies the whole program of a step (the page may show only a part of it).
for (const box of document.querySelectorAll(".program")) {
  const code = (box.querySelector("details code") || box.querySelector("code")).cloneNode(true);
  for (const x of code.querySelectorAll(".gone")) x.remove();
  for (const x of code.querySelectorAll("ins")) x.append("\n");
  const button = document.createElement("button");
  button.className = "copy";
  button.type = "button";
  button.textContent = "Copy the whole program";
  button.onclick = async () => {
    try {
      await navigator.clipboard.writeText(code.textContent.trimEnd() + "\n");
      button.textContent = "Copied";
    } catch {
      button.textContent = "Could not copy: select the text instead";
    }
    setTimeout(() => { button.textContent = "Copy the whole program"; }, 2000);
  };
  // Under a short program; over a long one, where it can be seen
  if (box.querySelector("pre").offsetHeight > 1200) { button.classList.add("over"); box.prepend(button); }
  else box.append(button);
}
