const uploadForm = document.querySelector("#upload-form");
const questionForm = document.querySelector("#question-form");
const documentStatus = document.querySelector("#document-status");
const message = document.querySelector("#message");
const answerCard = document.querySelector("#answer-card");
const answerText = document.querySelector("#answer");
const sources = document.querySelector("#sources");
const context = document.querySelector("#context");

let documentId = "";

uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearAnswer();
  setMessage("");

  const formData = new FormData(uploadForm);
  const button = uploadForm.querySelector("button");
  button.disabled = true;
  documentStatus.textContent = "Indexing document...";

  try {
    const response = await fetch("/api/upload", {
      method: "POST",
      body: formData,
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Upload failed.");
    }
    documentId = data.document_id;
    documentStatus.textContent = `Indexed ${data.filename} (${data.chunks} chunks).`;
  } catch (error) {
    documentId = "";
    documentStatus.textContent = "No document indexed.";
    setMessage(error.message);
  } finally {
    button.disabled = false;
  }
});

questionForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearAnswer();
  setMessage("");

  if (!documentId) {
    setMessage("Upload a PDF before asking a question.");
    return;
  }

  const question = new FormData(questionForm).get("question");
  const button = questionForm.querySelector("button");
  button.disabled = true;

  try {
    const response = await fetch("/api/ask", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ document_id: documentId, question }),
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Question failed.");
    }
    renderAnswer(data);
  } catch (error) {
    setMessage(error.message);
  } finally {
    button.disabled = false;
  }
});

function renderAnswer(data) {
  answerText.textContent = data.answer;
  sources.textContent = data.pages.length
    ? `Sources: ${data.pages.map((page) => `page ${page}`).join(", ")}`
    : "";
  answerCard.classList.remove("hidden");

  context.innerHTML = "";
  for (const item of data.context) {
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    const paragraph = document.createElement("p");

    summary.textContent = `Page ${item.page} - score ${item.score}`;
    paragraph.textContent = item.text;
    details.append(summary, paragraph);
    context.append(details);
  }
}

function clearAnswer() {
  answerCard.classList.add("hidden");
  answerText.textContent = "";
  sources.textContent = "";
  context.innerHTML = "";
}

function setMessage(text) {
  message.textContent = text;
}
