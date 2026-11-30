// The browser handles display and downloads. Python does every grammar step.
export {};
interface Rule {
  lhs: string;
  rhs: string[];
  text: string;
}

interface Grammar {
  text: string;
  declarations: string[];
  variables: string[];
  terminals: string[];
  start: string;
  rules: Rule[];
}

interface Snapshot {
  stage: string;
  explanation: string;
  grammar: Grammar;
}

interface Conversion {
  complete: boolean;
  snapshots: Snapshot[];
  checks: {
    valid: boolean;
    sourceHasEpsilon: boolean;
    epsilonPreserved: boolean;
    issues: string[];
  };
}

interface Failure {
  error: { message: string; hint?: string; line?: number | null };
}

const labels = [
  "Original grammar", "Start symbol", "Remove epsilon", "Remove units",
  "Remove unused", "Replace terminals", "Binary rules", "Final CNF",
];

const examples: Record<string, string> = {
  matching: "V = {S}\nSigma = {a, b}\nStart = S\nS -> aSb | epsilon",
  nullable: "V = {S, A, B}\nSigma = {a, b}\nStart = S\nS -> A B\nA -> a A | epsilon\nB -> b B | epsilon",
  tokens: "V = {Expr, Term, Tail}\nSigma = {id, +}\nStart = Expr\nExpr -> Term | Term Tail\nTerm -> id\nTail -> + Term Tail | + Term",
};

function element<T extends HTMLElement>(id: string): T {
  const found = document.getElementById(id);
  if (!found) throw new Error(`Missing element: ${id}`);
  return found as T;
}

const input = element<HTMLTextAreaElement>("grammar-input");
const runButton = element<HTMLButtonElement>("run");
const saveButton = element<HTMLButtonElement>("save-result");
const status = element("status");
const steps = element("steps");
const errorBox = element("input-error");
const previousButton = element<HTMLButtonElement>("previous");
const nextButton = element<HTMLButtonElement>("next");
let conversion: Conversion | null = null;
let selected = 0;
let revision = 0;
let activeRequest: AbortController | null = null;

function setStatus(message: string, kind = ""): void {
  status.textContent = message;
  status.className = "status" + (kind ? ` is-${kind}` : "");
}

function clearResults(message = "Ready when you are"): void {
  revision++;
  activeRequest?.abort();
  activeRequest = null;
  conversion = null;
  runButton.disabled = false;
  runButton.textContent = "Convert grammar →";
  saveButton.disabled = true;
  element("empty-state").hidden = false;
  element("step-view").hidden = true;
  errorBox.hidden = true;
  input.removeAttribute("aria-invalid");
  setStatus(message);
  for (const button of steps.querySelectorAll("button")) {
    button.disabled = true;
    button.removeAttribute("aria-current");
  }
}

function ruleKey(rule: Rule): string {
  return JSON.stringify([rule.lhs, rule.rhs]);
}

function renderRules(current: Grammar, before: Grammar | undefined): void {
  const previousKeys = new Set(before?.rules.map(ruleKey));
  const currentKeys = new Set(current.rules.map(ruleKey));
  const removed = before?.rules.filter(rule => !currentKeys.has(ruleKey(rule))) ?? [];
  let addedCount = 0;
  const rulesView = element("rules");
  rulesView.replaceChildren();
  for (const rule of current.rules) {
    const line = document.createElement("span");
    const added = before !== undefined && !previousKeys.has(ruleKey(rule));
    line.className = "rule-row" + (added ? " is-added" : "");
    line.textContent = rule.text;
    if (added) { addedCount++; line.title = "Added rule"; }
    rulesView.append(line);
  }
  if (current.rules.length === 0) {
    const line = document.createElement("span");
    line.className = "empty-rules";
    line.textContent = "No productions. This grammar generates no terminal words.";
    rulesView.append(line);
  }
  element("change-count").textContent = before
    ? `${addedCount} added · ${removed.length} removed` : "Original rules";
  const removedPanel = element<HTMLDetailsElement>("removed");
  removedPanel.hidden = removed.length === 0;
  removedPanel.open = false;
  element("removed-summary").textContent = `${removed.length} removed ${removed.length === 1 ? "rule" : "rules"}`;
  element("removed-rules").textContent = removed.map(rule => rule.text).join("\n");
}

function renderChecks(): void {
  if (!conversion) return;
  const checks = element("checks");
  checks.className = "checks" + (conversion.complete ? "" : " is-error");
  checks.replaceChildren();
  const heading = document.createElement("p");
  heading.className = "check-heading";
  heading.textContent = conversion.complete ? "✓ Final CNF checks passed" : "Final CNF checks failed";
  const epsilon = document.createElement("p");
  epsilon.textContent = conversion.checks.epsilonPreserved
    ? `Empty word preserved · ${conversion.checks.sourceHasEpsilon ? "included" : "not included"}`
    : "Empty-word membership changed.";
  const limit = document.createElement("p");
  limit.className = "check-limit";
  limit.textContent = "Rule shapes and empty-word checks do not prove full language equivalence.";
  checks.append(heading, epsilon);
  for (const message of conversion.checks.issues) {
    const issue = document.createElement("p");
    issue.textContent = message;
    checks.append(issue);
  }
  checks.append(limit);
}

function selectStep(index: number): void {
  const snapshot = conversion?.snapshots[index];
  if (!conversion || !snapshot) return;
  selected = index;
  for (const [number, button] of [...steps.querySelectorAll("button")].entries()) {
    if (number === index) button.setAttribute("aria-current", "step");
    else button.removeAttribute("aria-current");
  }
  const active = steps.querySelector<HTMLElement>('[aria-current="step"]');
  if (active && steps.scrollWidth > steps.clientWidth) {
    steps.scrollLeft += active.getBoundingClientRect().left - steps.getBoundingClientRect().left - 10;
  }
  element("step-number").textContent = `STEP ${index + 1} OF ${conversion.snapshots.length}`;
  element("step-title").textContent = labels[index] ?? snapshot.stage;
  element("explanation").textContent = snapshot.explanation +
    (snapshot.stage === "final" ? " Highlights compare final rules with your original grammar." : "");
  const grammar = snapshot.grammar;
  const before = conversion.snapshots[snapshot.stage === "final" ? 0 : index - 1]?.grammar;
  element("variable-count").textContent = String(grammar.variables.length);
  element("terminal-count").textContent = String(grammar.terminals.length);
  element("rule-count").textContent = String(grammar.rules.length);
  const start = element("start-variable");
  start.textContent = grammar.start;
  start.className = before && grammar.start !== before.start ? "changed-start" : "";
  renderRules(grammar, before);
  renderChecks();
  previousButton.disabled = index === 0;
  nextButton.disabled = index === conversion.snapshots.length - 1;
}

async function run(): Promise<void> {
  if (runButton.disabled) return;
  clearResults();
  const requestRevision = revision;
  const controller = new AbortController();
  activeRequest = controller;
  runButton.disabled = true;
  runButton.textContent = "Converting…";
  setStatus("Converting…");
  try {
    const response = await fetch("/api/convert", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: input.value }),
      signal: controller.signal,
    });
    const data = await response.json() as Conversion | Failure;
    if (revision !== requestRevision) return;
    if ("error" in data) {
      errorBox.textContent = data.error.message + (data.error.hint ? `\nTry this: ${data.error.hint}` : "");
      errorBox.hidden = false;
      input.setAttribute("aria-invalid", "true");
      setStatus("Check your input", "error");
      if (data.error.line) {
        const lines = input.value.split("\n");
        const start = lines.slice(0, data.error.line - 1).reduce((total, line) => total + line.length + 1, 0);
        input.focus();
        input.setSelectionRange(start, start + (lines[data.error.line - 1]?.length ?? 0));
      }
      return;
    }
    if (!response.ok || !Array.isArray(data.snapshots) || data.snapshots.length !== labels.length) {
      throw new Error("Unexpected conversion response.");
    }
    conversion = data;
    element("empty-state").hidden = true;
    element("step-view").hidden = false;
    for (const button of steps.querySelectorAll("button")) button.disabled = false;
    saveButton.disabled = !data.complete;
    setStatus(data.complete ? "CNF checks passed" : "Checks failed", data.complete ? "success" : "error");
    selectStep(data.snapshots.length - 1);
  } catch (error) {
    if (controller.signal.aborted || revision !== requestRevision) return;
    errorBox.textContent = "Could not reach the converter. Keep the launch window open and try again.";
    errorBox.hidden = false;
    setStatus("Connection problem", "error");
  } finally {
    if (revision === requestRevision) {
      activeRequest = null;
      runButton.disabled = false;
      runButton.textContent = "Convert grammar →";
    }
  }
}

function download(filename: string, text: string): void {
  const address = URL.createObjectURL(new Blob([text], { type: "text/plain;charset=utf-8" }));
  const link = document.createElement("a");
  link.href = address;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(address), 1000);
}

labels.forEach((label, index) => {
  const button = document.createElement("button");
  button.className = "step";
  button.disabled = true;
  button.dataset.step = String(index);
  const number = document.createElement("span");
  number.className = "step-number";
  number.textContent = String(index + 1).padStart(2, "0");
  const title = document.createElement("span");
  title.textContent = label;
  button.append(number, title);
  button.addEventListener("click", () => selectStep(index));
  steps.append(button);
});

input.value = examples.matching ?? "";
input.addEventListener("input", () => clearResults("Input changed · convert again"));
runButton.addEventListener("click", () => void run());
element("load-example").addEventListener("click", () => {
  input.value = examples[element<HTMLSelectElement>("example").value] ?? "";
  clearResults();
});
element("clear").addEventListener("click", () => {
  input.value = "";
  clearResults();
  input.focus();
});
element("save-input").addEventListener("click", () => download("my_grammar.cfg", input.value));
saveButton.addEventListener("click", () => {
  const final = conversion?.snapshots.at(-1);
  if (conversion?.complete && final) download("final_cnf.cfg", final.grammar.text);
});
previousButton.addEventListener("click", () => selectStep(selected - 1));
nextButton.addEventListener("click", () => selectStep(selected + 1));
document.addEventListener("keydown", event => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    void run();
  }
});
clearResults();
