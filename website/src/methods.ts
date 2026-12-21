import "@fontsource-variable/archivo/wdth.css";
import "@fontsource-variable/source-serif-4";
import "./base.css";
import "./site.css";
import { loadData } from "./data";

// The methods page lists every claim from data.json, the same file the study page reads.
const status = document.querySelector<HTMLElement>("#status")!;
const errorBox = document.querySelector<HTMLElement>("#error")!;
const list = document.querySelector<HTMLOListElement>("#claims-list")!;

async function start(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = await loadData();
    list.replaceChildren(...data.claims.map((c) => {
      const li = document.createElement("li");
      li.id = `claim-${c.id}`;
      const label = document.createElement("span");
      label.className = "claim-label";
      label.textContent = `${c.id}, ${String((c as { label?: string }).label ?? "")}`;
      li.append(label, document.createTextNode(c.text));
      return li;
    }));
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

document.querySelector("#retry")!.addEventListener("click", () => void start());
void start();
