const state = {
  dashboard: null,
  videos: [],
  students: [],
};

const pageTitles = {
  dashboard: "数据总览",
  students: "学生管理",
  videos: "视频管理",
  history: "历史成绩",
  reports: "报告中心",
};

const sportOptions = [
  ["pull-up", "引体向上"],
  ["push-up", "俯卧撑"],
  ["sit-up", "仰卧起坐"],
  ["walk", "步行"],
  ["squat", "深蹲"],
  ["jump", "开合跳"],
];

async function requestJson(url, options = {}) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || "请求失败");
  }
  return response.json();
}

function $(selector) {
  return document.querySelector(selector);
}

function showToast(message) {
  const toast = $("#toast");
  toast.textContent = message;
  toast.classList.remove("hidden");
  setTimeout(() => toast.classList.add("hidden"), 2200);
}

function switchPage(page) {
  document.querySelectorAll(".nav-item").forEach((item) => {
    item.classList.toggle("active", item.dataset.page === page);
  });
  document.querySelectorAll(".page").forEach((section) => {
    section.classList.remove("active");
  });
  $(`#${page}Page`).classList.add("active");
  $("#pageTitle").textContent = pageTitles[page];
  if (page === "students") loadStudents();
  if (page === "videos") loadVideos();
  if (page === "history") renderHistory();
}

async function loadDashboard() {
  state.dashboard = await requestJson("/api/dashboard");
  $("#studentCount").textContent = state.dashboard.studentCount;
  $("#videoCount").textContent = state.dashboard.videoCount;
  $("#totalCount").textContent = state.dashboard.totalCount;
  $("#avgScore").textContent = state.dashboard.avgScore;

  const max = Math.max(...state.dashboard.sportSummary.map((item) => item.count), 1);
  $("#sportBars").innerHTML = state.dashboard.sportSummary
    .map(
      (item) => `
      <div class="bar-row">
        <strong>${item.type}</strong>
        <div class="bar"><span style="width:${(item.count / max) * 100}%"></span></div>
        <em>${item.count}</em>
      </div>
    `,
    )
    .join("");
}

async function loadStudents() {
  const keyword = encodeURIComponent($("#studentKeyword").value.trim());
  state.students = await requestJson(`/api/students?keyword=${keyword}`);
  $("#studentsTable").innerHTML = state.students
    .map(
      (student) => `
      <tr>
        <td>${student.uid}</td>
        <td>${student.name}</td>
        <td>${student.sex}</td>
        <td>${student.age}</td>
        <td>${student.height} cm</td>
        <td>${student.weight} kg</td>
        <td>${student.createdAt}</td>
      </tr>
    `,
    )
    .join("");
}

async function loadVideos() {
  const keyword = encodeURIComponent($("#videoKeyword").value.trim());
  const type = encodeURIComponent($("#sportFilter").value);
  state.videos = await requestJson(`/api/videos?keyword=${keyword}&type=${type}`);
  $("#videosTable").innerHTML = state.videos.map(renderVideoRow).join("");
  renderHistory();
}

function renderVideoRow(video) {
  return `
    <tr>
      <td>
        <strong>${video.studentName}</strong>
        <br><small>${video.uid}</small>
      </td>
      <td>${video.sportType}<br><small>${video.sportLabel}</small></td>
      <td>${video.filename}<br><small>${video.duration}</small></td>
      <td><strong>${video.count}</strong></td>
      <td><span class="score">${video.score}</span></td>
      <td><span class="status">${video.status}</span></td>
      <td>
        <div class="actions">
          <button class="tiny primary" onclick="viewVideo(${video.id})">查看</button>
          <button class="tiny success" onclick="scoreVideo(${video.id})">打分</button>
          <button class="tiny danger" onclick="deleteVideo(${video.id})">删除</button>
        </div>
      </td>
    </tr>
  `;
}

function renderHistory() {
  const videos = state.videos.length ? state.videos : [];
  $("#historyList").innerHTML = videos
    .slice(0, 8)
    .map(
      (video) => `
      <div class="history-item">
        <div>
          <strong>${video.studentName} · ${video.sportLabel}</strong>
          <p>${video.filename} / ${video.createdAt}</p>
        </div>
        <div>
          <span class="score">${video.score}</span>
          <strong>${video.count} 次</strong>
        </div>
      </div>
    `,
    )
    .join("");
}

function openModal(title, body) {
  $("#modalTitle").textContent = title;
  $("#modalBody").innerHTML = body;
  $("#modal").classList.remove("hidden");
}

function closeModal() {
  $("#modal").classList.add("hidden");
}

window.viewVideo = function viewVideo(id) {
  const video = state.videos.find((item) => item.id === id);
  if (!video) return;
  const videoSrc = video.path ? `/${video.path}` : "/assets/teacher_demo_squat_static.mp4";
  openModal(
    "训练视频详情",
    `
      <video src="${videoSrc}" controls muted style="width:100%;border-radius:18px;background:#000"></video>
      <div class="detail-grid" style="margin-top:16px">
        <div><span>学生</span><strong>${video.studentName} / ${video.uid}</strong></div>
        <div><span>运动类型</span><strong>${video.sportType}（${video.sportLabel}）</strong></div>
        <div><span>AI 计数</span><strong>${video.count} 次</strong></div>
        <div><span>动作评分</span><strong>${video.score} 分</strong></div>
        <div><span>训练时长</span><strong>${video.duration}</strong></div>
        <div><span>状态</span><strong>${video.status}</strong></div>
      </div>
    `,
  );
};

window.scoreVideo = async function scoreVideo(id) {
  const result = await requestJson(`/api/videos/${id}/score`, { method: "POST" });
  showToast(result.message);
  await loadVideos();
  await loadDashboard();
};

window.deleteVideo = async function deleteVideo(id) {
  if (!confirm("确定删除这条训练记录吗？")) return;
  const result = await requestJson(`/api/videos/${id}`, { method: "DELETE" });
  showToast(result.message);
  await loadVideos();
  await loadDashboard();
};

function openUploadModal() {
  const sportInputs = sportOptions
    .map(([value, label]) => `<option value="${value}">${value} - ${label}</option>`)
    .join("");
  openModal(
    "上传训练视频",
    `
      <form id="uploadForm" class="upload-form">
        <label>学号 <input name="uid" value="S24050101" /></label>
        <label>姓名 <input name="studentName" value="陈怀豪" /></label>
        <label>运动类型 <select name="sportType">${sportInputs}</select></label>
        <label>视频文件 <input name="file" type="file" accept="video/mp4,video/webm,video/avi" /></label>
        <button class="primary" type="submit">上传并 AI 分析</button>
      </form>
    `,
  );
  $("#uploadForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const result = await requestJson("/api/upload", {
      method: "POST",
      body: form,
    });
    showToast(`${result.message}：${result.count} 次 / ${result.score} 分`);
    closeModal();
    await loadVideos();
    await loadDashboard();
    switchPage("videos");
  });
}

function openDemoModal() {
  openModal(
    "备用演示视频",
    `
      <video src="/assets/teacher_demo_squat_static.mp4" controls autoplay muted style="width:100%;border-radius:18px;background:#000"></video>
      <p style="color:#99b8b0">此素材由参考文档动作图生成，可在没有本地视频时展示视频管理与姿态识别流程。</p>
    `,
  );
}

function bindEvents() {
  document.querySelectorAll(".nav-item").forEach((item) => {
    item.addEventListener("click", () => switchPage(item.dataset.page));
  });
  $("#searchStudentsBtn").addEventListener("click", loadStudents);
  $("#searchVideosBtn").addEventListener("click", loadVideos);
  $("#uploadBtn").addEventListener("click", openUploadModal);
  $("#openUploadBtn").addEventListener("click", openUploadModal);
  $("#openDemoBtn").addEventListener("click", openDemoModal);
  $("#closeModalBtn").addEventListener("click", closeModal);
  $("#modal").addEventListener("click", (event) => {
    if (event.target.id === "modal") closeModal();
  });
}

async function boot() {
  bindEvents();
  await Promise.all([loadDashboard(), loadStudents(), loadVideos()]);
}

boot().catch((error) => {
  console.error(error);
  showToast("页面加载失败，请确认 Flask 后端已启动");
});
