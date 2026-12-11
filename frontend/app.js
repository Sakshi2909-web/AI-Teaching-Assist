const API = "https://ai-teaching-assist-1.onrender.com";

let token = localStorage.getItem("ata_token") || "";
let currentRole = localStorage.getItem("ata_role") || "";
let currentName = localStorage.getItem("ata_name") || "User";
let authMode = "login";
let quizData = [];

const $ = id => document.getElementById(id);

/* COMMON FUNCTIONS */

function setStatus(id, message, ok = false) {
  const el = $(id);
  if (!el) return;

  el.textContent = message;
  el.style.color = ok ? "#239568" : "#d04c5a";
}

function headers() {
  return token
    ? { Authorization: `Bearer ${token}` }
    : {};
}

async function readResponse(res) {
  const data = await res.json();

  if (!res.ok) {
    throw new Error(data.detail || "Request failed");
  }

  return data;
}

/* AUTHENTICATION */

function showAuth() {
  $("authView").hidden = false;
  $("workspaceView").hidden = true;
}

function showWorkspace() {
  $("authView").hidden = true;
  $("workspaceView").hidden = false;

  $("userName").textContent = currentName;
  $("userRole").textContent = currentRole;

  $("avatar").textContent =
    (currentName[0] || "U").toUpperCase();

  $("teacherDashboard").hidden =
    currentRole !== "teacher";

  $("studentDashboard").hidden =
    currentRole !== "student";

  $("navDocs").textContent =
    currentRole === "teacher"
      ? "▤ My Documents"
      : "▤ Study Materials";

  $("uploadCard").hidden =
    currentRole !== "teacher";

  $("navQuiz").hidden =
    currentRole !== "student";

  switchPage("dashboard");
}

function setMode(mode) {
  authMode = mode;

  $("loginTab").classList.toggle(
    "selected",
    mode === "login"
  );

  $("registerTab").classList.toggle(
    "selected",
    mode === "register"
  );

  $("nameField").hidden =
    mode !== "register";

  $("roleField").hidden =
    mode !== "register";

  $("authSubmit").textContent =
    mode === "login" ? "Login" : "Create account";

  setStatus("authStatus", "");
}

$("loginTab").onclick = () => setMode("login");
$("registerTab").onclick = () => setMode("register");

$("authForm").onsubmit = async e => {
  e.preventDefault();

  setStatus("authStatus", "Please wait...");

  const payload = {
    email: $("email").value.trim(),
    password: $("password").value
  };

  let path = "/auth/login";

  if (authMode === "register") {
    path = "/auth/register";

    payload.name = $("name").value.trim();
    payload.role = $("role").value;
  }

  try {
    const res = await fetch(API + path, {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    const data = await readResponse(res);

    if (authMode === "register") {
      setStatus(
        "authStatus",
        "Registration successful. Please login.",
        true
      );

      setMode("login");
      return;
    }

    token = data.access_token;
    currentRole = data.role;
    currentName = $("email").value.split("@")[0];

    localStorage.setItem("ata_token", token);
    localStorage.setItem("ata_role", currentRole);
    localStorage.setItem("ata_name", currentName);

    showWorkspace();
    await loadDocuments();

  } catch (err) {
    setStatus("authStatus", err.message);
  }
};

/* LOGOUT */

$("logoutBtn").onclick = () => {
  token = "";
  currentRole = "";
  currentName = "User";
  quizData = [];

  localStorage.removeItem("ata_token");
  localStorage.removeItem("ata_role");
  localStorage.removeItem("ata_name");

  showAuth();
};

/* NAVIGATION */

function switchPage(page) {
  const pages = [
    "dashboard",
    "chat",
    "docs",
    "quiz"
  ];

  pages.forEach(name => {
    const section = $(name + "Page");

    if (section) {
      section.hidden = name !== page;
    }

    const navId =
      "nav" + name.charAt(0).toUpperCase() + name.slice(1);

    const nav = $(navId);

    if (nav) {
      nav.classList.toggle("active", name === page);
    }
  });

  const titles = {
    dashboard: "Dashboard",
    chat: "AI Chat",
    docs: currentRole === "teacher"
      ? "My Documents"
      : "Study Materials",
    quiz: "Take Quiz"
  };

  $("pageTitle").textContent =
    titles[page] || "Dashboard";

  if (page === "docs" || page === "quiz") {
    loadDocuments();
  }
}

$("navDashboard").onclick =
  () => switchPage("dashboard");

$("navChat").onclick =
  () => switchPage("chat");

$("navDocs").onclick =
  () => switchPage("docs");

$("navQuiz").onclick =
  () => switchPage("quiz");

/* DASHBOARD BUTTONS */

$("teacherUploadBtn").onclick = () => {
  switchPage("docs");
};

$("teacherDocsBtn").onclick = () => {
  switchPage("docs");
};

$("studentMaterialsBtn").onclick = () => {
  switchPage("docs");
};

$("studentQuizBtn").onclick = () => {
  switchPage("quiz");
};

/* AI CHAT */

function addMessage(text, who) {
  const row = document.createElement("div");
  row.className = `message ${who}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;

  row.appendChild(bubble);

  $("chatMessages").appendChild(row);

  $("chatMessages").scrollTop =
    $("chatMessages").scrollHeight;

  return bubble;
}

$("chatForm").onsubmit = async e => {
  e.preventDefault();

  const question = $("question").value.trim();

  if (!question) return;

  addMessage(question, "user");

  $("question").value = "";

  const pending = addMessage(
    "Thinking...",
    "assistant"
  );

  try {
    const res = await fetch(API + "/chat/ask", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        ...headers()
      },
      body: JSON.stringify({ question })
    });

    const data = await readResponse(res);

    pending.textContent =
      data.answer || "No answer returned.";

    if (data.sources?.length) {
      const src = document.createElement("small");

      src.textContent =
        "\n\nSources: " +
        data.sources.map(s =>
          `Document ${s.document_id}, chunk ${s.chunk_index}`
        ).join(" • ");

      pending.appendChild(src);
    }

  } catch (err) {
    pending.textContent = "Error: " + err.message;
  }
};

/* TEACHER PDF UPLOAD */

$("uploadForm").onsubmit = async e => {
  e.preventDefault();

  if (currentRole !== "teacher") {
    setStatus(
      "uploadStatus",
      "Only teachers can upload PDFs."
    );
    return;
  }

  const file = $("pdfFile").files[0];

  if (!file) return;

  const form = new FormData();
  form.append("file", file);

  setStatus("uploadStatus", "Uploading PDF...");

  try {
    const res = await fetch(
      API + "/documents/upload",
      {
        method: "POST",
        headers: headers(),
        body: form
      }
    );

    const data = await readResponse(res);

    setStatus(
      "uploadStatus",
      "PDF uploaded. Processing...",
      true
    );

    const process = await fetch(
      API + `/documents/${data.document_id}/process`,
      {
        method: "POST",
        headers: headers()
      }
    );

    const result = await readResponse(process);

    const chunks =
      result.stored_vectors ?? result.total_chunks ?? "";

    setStatus(
      "uploadStatus",
      `PDF processed successfully. ${chunks} chunks stored.`,
      true
    );

    $("pdfFile").value = "";

    await loadDocuments();

  } catch (err) {
    setStatus("uploadStatus", err.message);
  }
};

/* LOAD TEACHER AND STUDENT DOCUMENTS */

async function loadDocuments() {
  if (!token) return;

  const list = $("documentList");

  list.textContent = "Loading documents...";

  const endpoint =
    currentRole === "teacher"
      ? "/documents/my-documents"
      : "/documents/shared";

  try {
    const res = await fetch(
      API + endpoint,
      {
        headers: headers()
      }
    );

    const data = await readResponse(res);

    if (!Array.isArray(data)) {
      throw new Error("Unexpected document response.");
    }

    list.innerHTML = "";

    const quizSelect = $("quizDocument");

    const previousSelection = quizSelect.value;

    quizSelect.innerHTML =
      '<option value="">Select a PDF</option>';

    if (data.length === 0) {
      list.innerHTML =
        '<p class="muted">No documents available yet.</p>';

      return;
    }

    data.forEach(doc => {
      const item = document.createElement("div");
      item.className = "document";

      const left = document.createElement("div");

      left.textContent =
        doc.filename || "Study Material";

      const small = document.createElement("small");

      small.textContent =
        "Document ID: " + doc.id;

      left.appendChild(small);

      const tag = document.createElement("span");

      tag.className = "tag";

      tag.textContent =
        currentRole === "teacher"
          ? "Uploaded"
          : "Available";

      item.append(left, tag);

      list.appendChild(item);

      const option = document.createElement("option");

      option.value = doc.id;
      option.textContent =
        doc.filename || "Study Material";

      quizSelect.appendChild(option);
    });

    if (previousSelection) {
      quizSelect.value = previousSelection;
    }

  } catch (err) {
    list.textContent = err.message;
  }
}

$("refreshDocs").onclick = loadDocuments;

/* GENERATE QUIZ */

$("generateQuiz").onclick = async () => {
  if (currentRole !== "student") {
    setStatus(
      "quizStatus",
      "Only students can generate quizzes."
    );
    return;
  }

  const documentId = $("quizDocument").value;

  const count = Number(
    $("questionCount").value
  );

  if (!documentId) {
    setStatus(
      "quizStatus",
      "Please select a study material."
    );
    return;
  }

  setStatus(
    "quizStatus",
    "Generating your AI quiz..."
  );

  $("quizQuestions").innerHTML = "";
  $("quizResult").innerHTML = "";
  $("submitQuiz").hidden = true;

  quizData = [];

  try {
    const res = await fetch(
      API + "/quiz/generate",
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...headers()
        },
        body: JSON.stringify({
          document_id: Number(documentId),
          number_of_questions: count
        })
      }
    );

    const data = await readResponse(res);

    quizData = Array.isArray(data)
      ? data
      : data.questions || [];

    if (!quizData.length) {
      throw new Error(
        "No questions were returned by the server."
      );
    }

    renderQuiz();

    setStatus(
      "quizStatus",
      "Quiz generated successfully!",
      true
    );

    $("submitQuiz").hidden = false;

  } catch (err) {
    setStatus("quizStatus", err.message);
  }
};

/* DISPLAY QUIZ QUESTIONS */

function renderQuiz() {
  const container = $("quizQuestions");

  container.innerHTML = "";

  quizData.forEach((q, index) => {
    const card = document.createElement("div");

    card.className = "list-card";
    card.style.marginTop = "16px";

    const heading = document.createElement("h3");

    heading.textContent =
      `Q${index + 1}. ${q.question}`;

    card.appendChild(heading);

    q.options.forEach((option, optionIndex) => {
      const label = document.createElement("label");

      label.style.display = "block";
      label.style.margin = "12px 0";
      label.style.cursor = "pointer";

      const radio = document.createElement("input");

      radio.type = "radio";
      radio.name = `question_${index}`;
      radio.value = optionIndex;

      label.append(
        radio,
        document.createTextNode(" " + option)
      );

      card.appendChild(label);
    });

    container.appendChild(card);
  });
}

/* SUBMIT QUIZ AND CALCULATE SCORE */

$("submitQuiz").onclick = () => {
  if (!quizData.length) return;

  let score = 0;
  let answered = 0;

  // Check whether all questions are answered
  quizData.forEach((q, index) => {
    const selected = document.querySelector(
      `input[name="question_${index}"]:checked`
    );

    if (selected) {
      answered++;
    }
  });

  if (answered !== quizData.length) {
    setStatus(
      "quizStatus",
      `Please answer all questions. ${answered}/${quizData.length} answered.`
    );

    return;
  }

  // Calculate score and show feedback
  quizData.forEach((q, index) => {
    const selected = document.querySelector(
      `input[name="question_${index}"]:checked`
    );

    const selectedIndex = Number(selected.value);

    const correctIndex =
      Number(q.correct_option_index);

    const card =
      $("quizQuestions").children[index];

    const feedback = document.createElement("p");

    feedback.style.marginTop = "12px";

    if (selectedIndex === correctIndex) {
      score++;

      feedback.textContent =
        "Correct! " + q.explanation;

      feedback.style.color = "#239568";

    } else {
      feedback.textContent =
        `Incorrect. Correct answer: ${q.options[correctIndex]}. ${q.explanation}`;

      feedback.style.color = "#d04c5a";
    }

    card.appendChild(feedback);
  });

  // Display final result
  $("quizResult").innerHTML = "";

  const result = document.createElement("h2");

  result.textContent =
    `Your Score: ${score} / ${quizData.length}`;

  const percentage = document.createElement("p");

  percentage.textContent =
    `Percentage: ${Math.round(
      (score / quizData.length) * 100
    )}%`;

  $("quizResult").append(
    result,
    percentage
  );

  setStatus(
    "quizStatus",
    "Quiz submitted successfully!",
    true
  );

  $("submitQuiz").hidden = true;
};

/* INITIAL PAGE */

if (token) {
  showWorkspace();
  loadDocuments();
} else {
  showAuth();
}
