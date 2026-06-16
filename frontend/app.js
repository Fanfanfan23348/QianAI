const form = document.querySelector("#plan-form");
const loading = document.querySelector("#loading");
const result = document.querySelector("#result");
const wizard = document.querySelector("#wizard");
const questions = window.QianBTI.questions;
let wizardStep = 0;
let questionIndex = 0;
let answers = Array(questions.length).fill(null);
let currentPlan = null;
let activeDay = 0;
let map = null;
let markers = [];
let travelProfile = {};
let personaMatch = null;
let personaEnabled = true;
let poiCatalog = [];
let mustVisitIds = [];
let lodgings = [];
let activeLodgingIndex = 0;
let pickerMap = null;
let pickerMarker = null;
let destinationFilter = "all";
let addressSearchTimer = null;
let lodgingSearchController = null;
let lodgingSearchSequence = 0;
let routeRenderSequence = 0;

document.querySelector("#skip-persona").addEventListener("click", skipPersona);
document.querySelector(".prev-btn").addEventListener("click", () => showStep(personaEnabled ? 1 : 0));
document.querySelector(".result-back").addEventListener("click", () => {
  questionIndex = 0;
  answers = Array(questions.length).fill(null);
  showStep(0);
});
document.querySelector("#continue-to-plan").addEventListener("click", () => showStep(2));
document.querySelector(".back-question").addEventListener("click", () => {
  if (questionIndex === 0) return;
  questionIndex -= 1; renderQuestion();
});

let pendingGroupChoice = "情侣";
let previousPeopleCount = 2;
const groupPicker = document.querySelector("#group-picker");
const groupPickerOther = document.querySelector("#group-picker-other");
const peopleInput = document.querySelector("#people-input");
peopleInput.addEventListener("input", () => {
  if (!peopleInput.readOnly) previousPeopleCount = Number(peopleInput.value) || 2;
});

function syncPeopleWithGroup(group) {
  const solo = group === "一个人";
  const field = document.querySelector("#people-field");
  if (solo) {
    previousPeopleCount = Number(peopleInput.value) || previousPeopleCount;
    peopleInput.value = 1;
    peopleInput.readOnly = true;
  } else {
    peopleInput.readOnly = false;
    if (Number(peopleInput.value) === 1) {
      peopleInput.value = Math.max(2, previousPeopleCount);
    }
  }
  field.classList.toggle("hidden", solo);
}

document.querySelector("#open-group-picker").addEventListener("click", () => {
  groupPicker.classList.remove("hidden");
});
document.querySelector("#close-group-picker").addEventListener("click", () => {
  groupPicker.classList.add("hidden");
});
document.querySelectorAll(".group-options button").forEach(button => {
  button.addEventListener("click", () => {
    pendingGroupChoice = button.dataset.group;
    document.querySelectorAll(".group-options button").forEach(item =>
      item.classList.toggle("active", item === button)
    );
    groupPickerOther.classList.toggle("hidden", pendingGroupChoice !== "other");
    if (pendingGroupChoice === "other") groupPickerOther.focus();
  });
});
document.querySelector("#confirm-group").addEventListener("click", () => {
  const custom = groupPickerOther.value.trim();
  if (pendingGroupChoice === "other" && !custom) return groupPickerOther.focus();
  const label = pendingGroupChoice === "other" ? custom : pendingGroupChoice;
  document.querySelector("#group-choice-value").value = pendingGroupChoice;
  document.querySelector("#group-choice-label").textContent = label;
  document.querySelector("#group-other").value = custom;
  syncPeopleWithGroup(pendingGroupChoice);
  groupPicker.classList.add("hidden");
});

function skipPersona() {
  personaEnabled = false;
  personaMatch = null;
  travelProfile = {};
  showStep(2);
}
document.querySelector(".question-next").addEventListener("click", () => {
  const picked = document.querySelector('input[name="quiz-answer"]:checked');
  if (!picked) return document.querySelector("#question-card").classList.add("shake");
  answers[questionIndex] = Number(picked.value);
  if (questionIndex < questions.length - 1) { questionIndex += 1; renderQuestion(); }
  else { renderPersonality(); showStep(1); }
});

function showStep(step) {
  wizardStep = step;
  document.querySelectorAll(".wizard-step").forEach((el, index) => el.classList.toggle("hidden", index !== step));
  const labels = ["发现旅行人格", "查看你的推荐", "完善具体行程"];
  document.querySelector("#progress-label").textContent = labels[step];
  document.querySelector("#progress-count").textContent = `${step + 1} / 3`;
  document.querySelector("#progress-bar").style.width = `${(step + 1) / 3 * 100}%`;
  if (step === 0) renderQuestion();
  window.scrollTo({top:0, behavior:"smooth"});
}

function renderQuestion() {
  const q = questions[questionIndex];
  const completed = answers.filter(answer => answer !== null).length;
  const backButton = document.querySelector(".back-question");
  backButton.disabled = questionIndex === 0;
  document.querySelector("#question-index").textContent = questionIndex + 1;
  document.querySelector("#quiz-progress-text").textContent =
    `已完成 ${completed} / ${questions.length}`;
  document.querySelector("#quiz-progress-bar").style.width =
    `${completed / questions.length * 100}%`;
  document.querySelector("#question-card").classList.remove("shake");
  document.querySelector("#question-card").innerHTML = `
    <p class="question-number">QIANBTI ${String(questionIndex + 1).padStart(2, "0")}</p>
    <h3>${q.title}</h3>
    ${q.options.map((option,index) => `
      <label class="answer-option">
        <input type="radio" name="quiz-answer" value="${index}" ${answers[questionIndex] === index ? "checked" : ""}>
        <span><b>${String.fromCharCode(65 + index)}</b>${option.text}</span>
      </label>`).join("")}`;
}

function renderPersonality() {
  personaEnabled = true;
  document.querySelector("#personality-result").classList.remove("hidden");
  document.querySelector("#profile-title").classList.remove("hidden");
  document.querySelector("#profile-bars").classList.remove("hidden");
  travelProfile = window.QianBTI.scoreAnswers(answers);
  personaMatch = window.QianBTI.match(travelProfile);
  const personaStory = buildPersonaStory(travelProfile, personaMatch.primary);
  document.querySelector("#persona-result").textContent = personaMatch.primary.code;
  document.querySelector("#persona-name").textContent = personaMatch.primary.name;
  document.querySelector("#persona-match").textContent =
    `画像匹配 ${Math.round(personaMatch.primary.similarity * 100)}%`;
  document.querySelector("#persona-tagline").textContent = `“${personaStory.tagline}”`;
  document.querySelector("#persona-tags").innerHTML =
    personaStory.tags.map(tag => `<span># ${tag}</span>`).join("");
  const personaImage = document.querySelector("#persona-image");
  personaImage.src = `/assets/personas/${personaMatch.primary.code.toLowerCase()}.webp`;
  personaImage.alt = `${personaMatch.primary.code} ${personaMatch.primary.name}`;
  document.querySelector("#persona-copy").textContent =
    personaMatch.primary.interpretation;
  document.querySelector("#persona-secondary").textContent =
    `你也带有 ${personaMatch.secondary.code} · ${personaMatch.secondary.name} 的旅行倾向。`;
  const labels = {
    pace:"行程密度", planning:"规划需求", physical:"体力强度", novelty:"小众探索",
    photography:"摄影偏好", food:"美食偏好", cultureDepth:"文化深度", weatherFlex:"天气适应"
  };
  document.querySelector("#profile-bars").innerHTML = Object.entries(labels).map(([key,label]) => {
    const value = travelProfile[key] ?? 50;
    return `<div class="profile-bar"><span>${label}</span><i><b style="width:${value}%"></b></i><em>${value}</em></div>`;
  }).join("");
  renderPersonaRecommendations();
}

function renderPersonaRecommendations() {
  const recommendations = [];
  const pace = travelProfile.pace ?? 50;
  const photography = travelProfile.photography ?? 50;
  const nature = travelProfile.nature ?? 50;
  const culture = travelProfile.cultureDepth ?? 50;
  recommendations.push(
    pace >= 58
      ? ["路线节奏", "适合重点密集、移动明确的城市探索线"]
      : ["路线节奏", "适合每天保留停留时间的松弛路线"]
  );
  recommendations.push(
    photography >= 58
      ? ["优先体验", "夜景、城市地标与自然观景机位"]
      : culture >= 58
        ? ["优先体验", "老城、人文建筑与在地故事"]
        : ["优先体验", "经典景点与本地生活混合安排"]
  );
  recommendations.push(
    nature >= 58
      ? ["贵阳适配", "山水景区与城区各安排一天更合适"]
      : ["贵阳适配", "以城区为中心，穿插一处近郊目的地"]
  );
  recommendations.push(
    photography >= 58
      ? ["推荐目的地", "甲秀楼 · 东山寺 · 青岩古镇"]
      : nature >= 58
        ? ["推荐目的地", "天河潭 · 南江大峡谷 · 阿哈湖"]
        : culture >= 58
          ? ["推荐目的地", "青岩古镇 · 贵州省博物馆 · 甲秀楼"]
          : ["推荐目的地", "甲秀楼 · 黔灵山公园 · 青岩古镇"]
  );
  document.querySelector("#persona-recommendations").innerHTML =
    recommendations.map(([label, text], index) => `
      <div><span>0${index + 1}</span><p><small>${label}</small><b>${text}</b></p></div>
    `).join("");
}

function buildPersonaStory(profile, persona) {
  const dimensions = [
    ["pace","行程密度","一天多看几个地方","慢下来才看得到细节"],
    ["planning","规划需求","时间表是安全感","临时改变也是旅行的一部分"],
    ["food","美食偏好","景点是配菜，本地味道才是主菜","吃饭顺路就好"],
    ["photography","摄影偏好","路线可以绕一点，好机位不能错过","比起照片更想留在当下"],
    ["novelty","小众探索","热门之外，才是你的地图起点","经典地标值得优先完成"],
    ["nature","自然偏好","山水会替你把旅行节奏调慢","城市街巷更让你兴奋"],
    ["cultureDepth","文化深度","到过不算懂过，故事也要带走","先感受现场，不必事事考据"],
    ["social","同行互动","快乐要和旅伴一起放大","一个人才能掌握自己的节奏"]
  ].map(([key,label,high,low]) => ({key,label,value:profile[key] ?? 50, high, low}))
    .sort((a,b) => Math.abs(b.value - 50) - Math.abs(a.value - 50));
  const lead = dimensions[0];
  return {
    tagline: lead.value >= 50 ? lead.high : lead.low,
    tags: dimensions.slice(0,3).map(item =>
      item.value >= 50 ? item.label : `低${item.label}`
    ),
    persona
  };
}

document.querySelector("#download-persona").addEventListener("click", downloadPersonaCard);

function localDate(offset = 0) {
  const value = new Date();
  value.setDate(value.getDate() + offset);
  return [
    value.getFullYear(),
    String(value.getMonth() + 1).padStart(2, "0"),
    String(value.getDate()).padStart(2, "0")
  ].join("-");
}

form.elements.start_date.value = localDate(0);
form.elements.end_date.value = localDate(1);
form.elements.start_date.min = localDate(0);
form.elements.end_date.min = localDate(0);
form.elements.start_date.addEventListener("change", () => {
  form.elements.end_date.min = form.elements.start_date.value;
  if (form.elements.end_date.value < form.elements.start_date.value) {
    form.elements.end_date.value = form.elements.start_date.value;
  }
  const max = new Date(`${form.elements.start_date.value}T12:00:00`);
  max.setDate(max.getDate() + 6);
  form.elements.end_date.max = [
    max.getFullYear(),
    String(max.getMonth() + 1).padStart(2, "0"),
    String(max.getDate()).padStart(2, "0")
  ].join("-");
  renderLodgingDays();
});
form.elements.end_date.addEventListener("change", renderLodgingDays);

function tripDateValues() {
  const start = new Date(`${form.elements.start_date.value}T12:00:00`);
  const end = new Date(`${form.elements.end_date.value}T12:00:00`);
  const dates = [];
  for (let current = new Date(start); current <= end && dates.length < 7; current.setDate(current.getDate() + 1)) {
    dates.push([
      current.getFullYear(),
      String(current.getMonth() + 1).padStart(2, "0"),
      String(current.getDate()).padStart(2, "0")
    ].join("-"));
  }
  return dates;
}

function renderLodgingDays() {
  const previous = Object.fromEntries(lodgings.map(item => [item.date, item]));
  lodgings = tripDateValues().map((date, index) => previous[date] || {
    date,
    name: index === 0 ? "贵阳老城区" : "",
    longitude: "",
    latitude: ""
  });
  const root = document.querySelector("#lodging-days");
  root.innerHTML = lodgings.map((item, index) => `<article class="lodging-card" data-index="${index}">
    <div class="lodging-day"><span>DAY ${index + 1}</span><b>${dateLabel(item.date)}</b></div>
    <div class="lodging-input-wrap"><input class="lodging-search" autocomplete="off" value="${escapeHtml(item.name || "")}" placeholder="${index ? "留空则沿用前一天" : "输入酒店、商圈或地址"}"><div class="lodging-suggestions address-suggestions hidden"></div></div>
    <button class="pick-lodging" type="button">地图选点</button>
    <small>${item.longitude ? "位置已确认" : index ? "可沿用上一天" : "请选择具体位置"}</small>
  </article>`).join("");
}

document.querySelector("#copy-lodging").addEventListener("click", () => {
  const first = lodgings[0];
  lodgings = lodgings.map(item => ({...first, date:item.date}));
  renderLodgingDays();
});

document.querySelector("#lodging-days").addEventListener("input", event => {
  if (!event.target.classList.contains("lodging-search")) return;
  const card = event.target.closest(".lodging-card");
  const index = Number(card.dataset.index);
  lodgings[index] = {...lodgings[index], name:event.target.value, longitude:"", latitude:""};
  clearTimeout(addressSearchTimer);
  lodgingSearchController?.abort();
  const sequence = ++lodgingSearchSequence;
  const keyword = event.target.value.trim();
  const suggestions = card.querySelector(".lodging-suggestions");
  document.querySelectorAll(".lodging-suggestions").forEach(item => {
    if (item !== suggestions) item.classList.add("hidden");
  });
  if (keyword.length < 2) {
    suggestions.classList.add("hidden");
    suggestions.innerHTML = "";
    return;
  }
  suggestions.innerHTML = `<div class="searching-row">正在查找附近位置…</div>`;
  suggestions.classList.remove("hidden");
  addressSearchTimer = setTimeout(async () => {
    lodgingSearchController = new AbortController();
    try {
      const response = await fetch(`/api/amap/search?keywords=${encodeURIComponent(keyword)}`, {
        signal: lodgingSearchController.signal
      });
      const data = await response.json();
      const currentInput = document.querySelector(`.lodging-card[data-index="${index}"] .lodging-search`);
      if (sequence !== lodgingSearchSequence || currentInput?.value.trim() !== keyword) return;
      renderLodgingSuggestions(index, data.items || []);
    } catch (error) {
      if (error.name === "AbortError") return;
      suggestions.classList.add("hidden");
    }
  }, 180);
});

function renderLodgingSuggestions(index, items) {
  const card = document.querySelector(`.lodging-card[data-index="${index}"]`);
  const root = card.querySelector(".lodging-suggestions");
  root.classList.toggle("hidden", !items.length);
  root.innerHTML = items.map((item, itemIndex) => `<button type="button" data-item="${itemIndex}"><b>${escapeHtml(item.name)}</b><span>${escapeHtml(item.district || "")}${item.address ? ` · ${escapeHtml(item.address)}` : ""}</span></button>`).join("");
  root.querySelectorAll("button").forEach(button => button.addEventListener("click", () => {
    const item = items[Number(button.dataset.item)];
    clearTimeout(addressSearchTimer);
    lodgingSearchController?.abort();
    lodgingSearchSequence += 1;
    lodgings[index] = {date:lodgings[index].date, name:item.name, longitude:item.longitude, latitude:item.latitude};
    root.classList.add("hidden");
    root.innerHTML = "";
    renderLodgingDays();
  }));
}

document.addEventListener("click", event => {
  if (!event.target.closest(".lodging-input-wrap")) {
    document.querySelectorAll(".lodging-suggestions").forEach(item => item.classList.add("hidden"));
  }
  if (!event.target.closest(".must-field")) {
    document.querySelector("#must-suggestions")?.classList.add("hidden");
  }
});

async function loadPois() {
  try {
    const response = await fetch("/api/pois");
    const data = await response.json();
    poiCatalog = data.items || [];
    document.querySelector("#destination-count").textContent =
      `${poiCatalog.length} 个目的地`;
    renderDestinationList();
  } catch (_) {
    poiCatalog = [];
    document.querySelector("#destination-count").textContent = "加载失败";
  }
}

function addMustVisit(id) {
  if (mustVisitIds.includes(id)) return;
  if (mustVisitIds.length >= 4) return alert("最多指定 4 个必去景点");
  mustVisitIds.push(id);
  renderMustVisits();
  renderDestinationList();
}

function renderMustVisits() {
  const selected = mustVisitIds.map(id => poiCatalog.find(item => item.map_poi_id === id)).filter(Boolean);
  document.querySelector("#must-selected").innerHTML = selected.length
    ? selected.map((item, index) => `<div class="selected-poi-card"><span>${index + 1}</span><b>${item.name}</b><small>${item.district || "贵阳"}</small><button type="button" data-id="${item.map_poi_id}" aria-label="移除 ${item.name}">×</button></div>`).join("")
    : "<small>还没有指定，系统将根据画像推荐</small>";
  document.querySelectorAll("#must-selected button").forEach(button => button.addEventListener("click", () => {
    mustVisitIds = mustVisitIds.filter(id => id !== button.dataset.id);
    renderMustVisits();
    renderDestinationList();
  }));
}

document.querySelector("#poi-list-search").addEventListener("input", renderDestinationList);
document.querySelectorAll(".destination-filter button").forEach(button => button.addEventListener("click", () => {
  destinationFilter = button.dataset.filter;
  document.querySelectorAll(".destination-filter button").forEach(item =>
    item.classList.toggle("active", item === button)
  );
  renderDestinationList();
}));

function renderDestinationList() {
  const root = document.querySelector("#poi-list");
  if (!root) return;
  const keyword = document.querySelector("#poi-list-search")?.value.trim().toLowerCase() || "";
  const items = poiCatalog.filter(item => {
    const matchesKeyword = !keyword ||
      `${item.name} ${item.district} ${item.category} ${item.address}`.toLowerCase().includes(keyword);
    const matchesFilter = destinationFilter === "all" || item.tags?.includes(destinationFilter);
    return matchesKeyword && matchesFilter;
  });
  root.innerHTML = items.length ? items.map(item => {
    const selected = mustVisitIds.includes(item.map_poi_id);
    return `<button class="destination-row ${selected ? "selected" : ""}" type="button" data-id="${item.map_poi_id}">
      <span class="destination-check">${selected ? "✓" : "+"}</span>
      <span class="destination-copy"><b>${item.name}</b><small>${item.district || "贵阳"} · ${item.category || "目的地"}</small></span>
      <em>${selected ? "已选" : (item.l2_status === "verified" ? "已验证" : "L2")}</em>
    </button>`;
  }).join("") : `<div class="destination-empty">没有找到匹配的目的地</div>`;
  root.querySelectorAll(".destination-row").forEach(button => button.addEventListener("click", () => {
    const id = button.dataset.id;
    if (mustVisitIds.includes(id)) {
      mustVisitIds = mustVisitIds.filter(item => item !== id);
      renderMustVisits();
      renderDestinationList();
    } else {
      addMustVisit(id);
    }
  }));
}

async function loadAmap() {
  const config = window.QIANTOUR_CONFIG || {};
  if (!config.amapKey) throw new Error("未配置高德 JS API Key");
  if (window.AMap) return window.AMap;
  window._AMapSecurityConfig = {securityJsCode: config.amapSecurityCode || ""};
  await Promise.race([
    new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = `https://webapi.amap.com/maps?v=2.0&key=${config.amapKey}`;
      script.onload = resolve;
      script.onerror = () => reject(new Error("高德地图加载失败"));
      document.head.appendChild(script);
    }),
    new Promise((_, reject) => setTimeout(() => reject(new Error("高德地图加载超时")), 8000))
  ]);
  return window.AMap;
}

document.querySelector("#lodging-days").addEventListener("click", async event => {
  const button = event.target.closest(".pick-lodging");
  if (!button) return;
  activeLodgingIndex = Number(button.closest(".lodging-card").dataset.index);
  const selected = lodgings[activeLodgingIndex];
  const modal = document.querySelector("#start-picker");
  modal.classList.remove("hidden");
  try {
    await loadAmap();
    pickerMap?.destroy?.();
    pickerMap = new AMap.Map("start-map", {
      zoom: 12,
      center: selected.longitude ? [selected.longitude, selected.latitude] : [106.713, 26.578],
      mapStyle: "amap://styles/light"
    });
    pickerMap.on("click", event => {
      const [longitude, latitude] = [event.lnglat.getLng(), event.lnglat.getLat()];
      lodgings[activeLodgingIndex] = {
        ...lodgings[activeLodgingIndex],
        longitude,
        latitude,
      };
      pickerMarker?.setMap(null);
      pickerMarker = new AMap.Marker({map: pickerMap, position: [longitude, latitude]});
      document.querySelector("#picker-address").textContent =
        `已选择 ${longitude.toFixed(5)}, ${latitude.toFixed(5)}`;
    });
  } catch (error) {
    document.querySelector("#picker-address").textContent = error.message;
  }
});
document.querySelector("#close-picker").addEventListener("click", () => document.querySelector("#start-picker").classList.add("hidden"));
document.querySelector("#confirm-start").addEventListener("click", () => {
  const selected = lodgings[activeLodgingIndex];
  if (!selected?.longitude) return alert("请先在地图上点击一个位置");
  if (!selected.name) selected.name = `第 ${activeLodgingIndex + 1} 天住宿地`;
  document.querySelector("#start-picker").classList.add("hidden");
  renderLodgingDays();
});

async function downloadPersonaCard() {
  if (!personaMatch) return;
  const image = document.querySelector("#persona-image");
  if (!image.complete) await image.decode();
  const canvas = document.createElement("canvas");
  canvas.width = 1080;
  canvas.height = 1440;
  const ctx = canvas.getContext("2d");
  ctx.fillStyle = "#f5f2ea";
  ctx.fillRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(image, 70, 70, 940, 940);
  ctx.fillStyle = "#183d32";
  ctx.fillRect(70, 1010, 940, 350);
  ctx.fillStyle = "#f7b39f";
  ctx.font = "700 30px sans-serif";
  ctx.fillText("QIANTOUR AI · GUIYANG", 125, 1085);
  ctx.fillStyle = "#ffffff";
  ctx.font = "800 112px sans-serif";
  ctx.fillText(personaMatch.primary.code, 120, 1215);
  ctx.font = "700 42px sans-serif";
  ctx.fillText(personaMatch.primary.name, 125, 1290);
  ctx.fillStyle = "#dbe9e2";
  ctx.font = "28px sans-serif";
  ctx.fillText(`副型 ${personaMatch.secondary.code} · ${personaMatch.secondary.name}`, 125, 1335);
  const link = document.createElement("a");
  link.download = `黔BTI-${personaMatch.primary.code}.png`;
  link.href = canvas.toDataURL("image/png");
  link.click();
}

function inferGroup(text) {
  if (/父母|老人|长辈/.test(text)) return "elderly";
  if (/孩子|儿童|亲子|宝宝/.test(text)) return "family";
  if (/独自|一个人|单人/.test(text)) return "solo";
  return "couple";
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = new FormData(form);
  const start = new Date(`${data.get("start_date")}T12:00:00`);
  const end = new Date(`${data.get("end_date")}T12:00:00`);
  const days = Math.round((end - start) / 86400000) + 1;
  if (days < 1 || days > 7) return alert("请选择连续 1-7 天行程");
  const normalizedLodgings = [];
  let previousLodging = null;
  for (const item of lodgings) {
    const current = item.name ? item : previousLodging ? {...previousLodging, date:item.date} : item;
    if (!current?.name) return alert("请至少填写第一天的住宿地");
    normalizedLodgings.push({...current, date:item.date});
    previousLodging = current;
  }
  const payload = {
    days, start_date:data.get("start_date"), end_date:data.get("end_date"),
    day_start:data.get("day_start"), day_end:data.get("day_end"),
    people:Number(data.get("people")),
    group:inferGroup(
      data.get("group_choice") === "other"
        ? String(data.get("group_other") || "")
        : String(data.get("group_choice") || "")
    ),
    group_text:data.get("group_choice") === "other"
      ? data.get("group_other")
      : data.get("group_choice"),
    pace:data.get("pace"),
    birth_date:data.get("birth_date"),
    persona_enabled:personaEnabled,
    persona_code:personaMatch?.primary.code || "FREE",
    persona_name:personaMatch?.primary.name || "自由旅行模式",
    secondary_persona:personaMatch?.secondary.code || "",
    travel_profile:personaEnabled ? travelProfile : {},
    interests:data.getAll("interest"), priority:data.get("priority"),
    start_name:normalizedLodgings[0].name,
    start_longitude:normalizedLodgings[0].longitude,
    start_latitude:normalizedLodgings[0].latitude,
    lodgings:normalizedLodgings,
    must_visit_ids:mustVisitIds,
    purpose_text:data.get("purpose_text"),
    ai_enabled:false
  };
  wizard.classList.add("hidden"); loading.classList.remove("hidden");
  try {
    const response = await fetch("/api/plans", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(payload)});
    if (!response.ok) throw new Error("路线生成失败");
    currentPlan = await response.json(); activeDay = 0; renderPlan();
    result.classList.remove("hidden"); result.scrollIntoView({behavior:"smooth"});
  } catch (error) {
    wizard.classList.remove("hidden"); alert(error.message);
  } finally { loading.classList.add("hidden"); }
});

document.querySelector("#replan").addEventListener("click", () => {
  result.classList.add("hidden"); wizard.classList.remove("hidden"); showStep(0);
});

function renderPlan() {
  document.querySelector("#result-title").textContent =
    `${dateLabel(currentPlan.trip_start)}—${dateLabel(currentPlan.trip_end)} · 贵阳`;
  document.querySelector("#result-summary").textContent = currentPlan.summary;
  const lodgingCount = new Set(
    (currentPlan.lodgings || []).map(item => item.name).filter(Boolean)
  ).size;
  document.querySelector("#trip-facts").innerHTML = `
    <div><small>行程天数</small><b>${currentPlan.days.length} 天</b></div>
    <div><small>住宿安排</small><b>${lodgingCount || 1} 处</b></div>
    <div><small>必去景点</small><b>${mustVisitIds.length || "智能推荐"}${mustVisitIds.length ? " 个" : ""}</b></div>`;
  const weather = currentPlan.weather || {};
  document.querySelector("#weather-summary").innerHTML = weather.available
    ? `<b>行程天气</b><span>${weather.summary}</span>`
    : `<b>行程天气</b><span>${weather.summary || "暂未获取到天气数据"}</span>`;
  const tabs = document.querySelector("#day-tabs");
  tabs.innerHTML = currentPlan.days.map((day,index) => `
    <button class="${index===activeDay?"active":""}" data-day="${index}">
      <b>${day.date_label}</b>
      <small>${day.theme}${day.weather ? ` · ${day.weather.day_weather}` : ""}</small>
      <em>${dayTransportSummary(day)}</em>
    </button>`).join("");
  tabs.querySelectorAll("button").forEach(button => button.addEventListener("click", () => { activeDay=Number(button.dataset.day); renderPlan(); }));
  const day = currentPlan.days[activeDay];
  closePoiPopup();
  renderDay(day);
  renderMap(day);
  document.querySelector("#route-overview").innerHTML = `<div><small>${day.date_label}</small><b>${day.theme}</b></div><span>${day.stops.length} 站 · ${dayTransportSummary(day)} · 往返 ${day.distance_km} km · ${day.weather?.day_weather || "暂无该日期预报"}</span>`;
}

function dateLabel(value) {
  if (!value) return "";
  const [, month, day] = value.split("-");
  return `${Number(month)}月${Number(day)}日`;
}

function focusStop(index) {
  if (map && markers[index]) { map.setZoomAndCenter(13, markers[index].getPosition()); markers[index].setAnimation?.("AMAP_ANIMATION_DROP"); }
  document.querySelectorAll("#map-stop-strip button").forEach(button =>
    button.classList.toggle("active", Number(button.dataset.index) === index)
  );
  openPoiPopup(currentPlan.days[activeDay].stops[index], index);
}

function transportLabel(value) {
  return ({walk:"步行",transit:"公交",taxi:"打车",drive:"自驾"})[value] || "交通";
}

function dayTransportSummary(day) {
  const values = [
    ...(day.stops || []).map(stop => transportLabel(stop.transport)),
    day.return_trip ? transportLabel(day.return_trip.transport) : "",
  ].filter(Boolean);
  return [...new Set(values)].join(" / ") || "交通规划中";
}

function evidenceTips(stop) {
  return (stop.play_guide?.steps || [])
    .filter(item => item && typeof item === "object" && item.text)
    .map(item => {
      const content = `<span>${escapeHtml(item.text)}</span>${item.published_at ? `<small>${escapeHtml(item.published_at)}</small>` : ""}`;
      return item.url
        ? `<a class="insight-tag-card" href="${escapeHtml(item.url)}" target="_blank" rel="noreferrer">${content}</a>`
        : `<span class="insight-tag-card">${content}</span>`;
    }).join("");
}

function openPoiPopup(stop, index) {
  const popup = document.querySelector("#poi-popup");
  const topics = stop.insight.topics?.map(item => `<span>${item.name}</span>`).join("") || "";
  const tips = evidenceTips(stop);
  const hasRecentInsight = stop.insight.available && stop.insight.fresh;
  const insightBlock = hasRecentInsight ? `
    <b>近10天游客印象</b>
    <p>${stop.insight.summary}</p>
    <div class="topic-row">${topics}</div>
    ${tips ? `<b class="recent-tip-title">近期玩法线索</b><div class="evidence-tips">${tips}</div>` : ""}` : "";
  popup.innerHTML = `<button class="popup-close" type="button">×</button>
    <small>第 ${index + 1} 站 · ${stop.start}</small><h3>${stop.name}</h3>
    <p>${stop.address || stop.district}</p>
    <div class="popup-meta"><span>${Math.round(stop.duration / 6) / 10} 小时</span><span>${transportLabel(stop.transport)}</span></div>
    ${stop.weather_tip ? `<div class="weather-pill">${stop.weather_tip}</div>` : ""}
    ${insightBlock}`;
  popup.classList.remove("hidden");
  popup.scrollTop = 0;
  popup.querySelector(".popup-close").addEventListener("click", closePoiPopup);
}

function closePoiPopup() {
  document.querySelector("#poi-popup")?.classList.add("hidden");
}

function renderDay(day) {
  const departure = day.stops[0];
  const returnTrip = day.return_trip;
  document.querySelector("#itinerary").innerHTML = `<div class="day-detail-head"><div><small>${day.date_label} · CITY WALK</small><h3>${day.theme}</h3><p>从 ${day.origin.name} 出发，沿着贵阳慢慢走。</p></div><span>${day.weather ? `${day.weather.day_weather} ${day.weather.night_temp}–${day.weather.day_temp}℃` : "暂无该日期预报"}</span></div>
    <div class="home-leg"><span>出发</span><div><b>${day.departure_time} · ${day.origin.name}</b><small>${departure ? `前往 ${departure.name} · ${transportLabel(departure.transport)} ${departure.travel_minutes} 分钟 · ${departure.travel_distance_km} km` : ""}</small></div></div>
    <div class="timeline">${day.stops.map((stop,index) => stopCard(stop,index,day)).join("")}</div>
    ${returnTrip ? `<div class="home-leg return"><span>返程</span><div><b>返回 ${returnTrip.to}</b><small>${returnTrip.depart} 出发 · ${transportLabel(returnTrip.transport)} ${returnTrip.travel_minutes} 分钟 · ${returnTrip.travel_distance_km} km · ${returnTrip.arrive} 抵达</small></div></div>` : ""}`;
}

function stopCard(stop,index,day) {
  const topics=stop.insight.topics?.map(topic=>`<span>${topic.name}</span>`).join("")||"";
  const tips=evidenceTips(stop);
  const fromName = index === 0 ? day.origin.name : day.stops[index - 1].name;
  const hasRecentInsight = stop.insight.available && stop.insight.fresh;
  const insightBlock = hasRecentInsight ? `
    <div class="insight-box">
      <div><b>近10天游客印象</b><small>小红书 · ${stop.insight.review_count} 条</small></div>
      <div class="topic-row">${topics}</div>
      ${tips ? `<div class="evidence-tips">${tips}</div>` : ""}
    </div>` : "";
  return `<article class="stop-card"><div class="time-col"><strong>${stop.start}</strong><i></i><small>${stop.end}</small></div><div class="stop-main">
    <div class="stop-heading"><div><p>0${index + 1} · ${stop.district}${stop.must_visit ? " · 你的必去" : ""}</p><h3>${stop.name}</h3></div><span>${Math.round(stop.duration/6)/10}h</span></div>
    <p class="address">${stop.address||"贵阳市"}</p>
    <div class="segment-info">从 ${fromName} 出发 · ${transportLabel(stop.transport)}约 ${stop.travel_minutes} 分钟 · ${stop.travel_distance_km} km</div>
    ${stop.weather_tip ? `<div class="stop-weather">${stop.weather_tip}</div>` : ""}
    ${insightBlock}
  </div></article>`;
}
function tagLabel(tag){return({culture:"人文",nature:"自然",family:"亲子",photography:"摄影",relax:"休闲",adventure:"探索"})[tag]||tag;}

async function renderMap(day) {
  const renderSequence = ++routeRenderSequence;
  const status=document.querySelector("#map-status"); status.classList.add("hidden");
  const config=window.QIANTOUR_CONFIG||{};
  if(!config.amapKey){showMapError(day,"地图暂时没有加载出来，路线信息仍可正常查看。");return;}
  try{
    await loadAmap();
    document.querySelector("#map").innerHTML="";
    map?.destroy?.();
    const center=[day.origin.longitude,day.origin.latitude];
    map=new AMap.Map("map",{zoom:10,center,mapStyle:"amap://styles/light",viewMode:"2D"});
    map.on("click", closePoiPopup);
    const strip = document.querySelector("#map-stop-strip");
    strip.innerHTML = day.stops.map((stop, index) => `
      <button type="button" data-index="${index}">
        <span>${index + 1}</span><b>${escapeHtml(stop.name)}</b>
      </button>`).join("");
    strip.querySelectorAll("button").forEach(button => button.addEventListener("click", event => {
      event.stopPropagation();
      focusStop(Number(button.dataset.index));
    }));
    const stopPath=day.stops.map(stop=>[stop.longitude,stop.latitude]);
    const home=[day.origin.longitude,day.origin.latitude];
    markers=day.stops.map((stop,index)=>{
      const marker=new AMap.Marker({
        map,
        position:stopPath[index],
        content:`<button class="map-marker-hit" type="button" aria-label="${escapeHtml(stop.name)}"><span class="map-marker"><i>${index+1}</i></span></button>`,
        title:stop.name,
        offset:new AMap.Pixel(-24,-48),
        clickable:true,
        bubble:false,
        zIndex:120 + index,
      });
      marker.on("click", event => {
        event?.stopPropagation?.();
        focusStop(index);
      });
      return marker;
    });
    new AMap.Marker({map,position:home,content:`<div class="map-marker home-marker"><span>住返</span></div>`,title:`住宿与返程终点 · ${day.origin.name}`,offset:new AMap.Pixel(-15,-30)});
    const points = [home, ...stopPath, home];
    let routedSegments = 0;
    for (let index = 0; index < points.length - 1; index += 1) {
      if (renderSequence !== routeRenderSequence) return;
      const transport = index < day.stops.length
        ? day.stops[index].transport
        : day.return_trip?.transport;
      if (
        await drawAmapSegment(points[index], points[index + 1], transport, {
          isReturn: index === points.length - 2,
          sequence: renderSequence,
        })
      ) {
        routedSegments += 1;
      }
    }
    if (renderSequence !== routeRenderSequence) return;
    if (routedSegments < points.length - 1) {
      status.textContent = `已按高德道路绘制 ${routedSegments}/${points.length - 1} 段，个别路段暂未返回。`;
      status.classList.remove("hidden");
    }
    map.setFitView();
  }catch(error){showMapError(day,"地图暂时没有加载出来，路线信息仍可正常查看。");}
}

function loadAmapRouteServices() {
  return new Promise(resolve => {
    AMap.plugin(["AMap.Driving", "AMap.Walking", "AMap.Transfer"], resolve);
  });
}

function routePath(response, transport) {
  if (transport === "transit") {
    return (response?.plans?.[0]?.segments || []).flatMap(segment => [
      ...(segment.walking?.steps || []).flatMap(step => step.path || []),
      ...(segment.bus?.buslines || []).flatMap(line => line.path || []),
    ]);
  }
  return (response?.routes?.[0]?.steps || []).flatMap(step => step.path || []);
}

async function drawAmapSegment(origin, destination, transport, options = {}) {
  await loadAmapRouteServices();
  const common = {
    hideMarkers: true,
    autoFitView: false,
    extensions: "base",
  };
  let service;
  if (transport === "walk") {
    service = new AMap.Walking(common);
  } else if (transport === "transit") {
    service = new AMap.Transfer({
      ...common,
      city: "贵阳市",
      policy: AMap.TransferPolicy?.LEAST_TIME,
    });
  } else {
    service = new AMap.Driving({
      ...common,
      policy: AMap.DrivingPolicy?.LEAST_TIME,
      showTraffic: false,
    });
  }
  return new Promise(resolve => {
    const drawResponse = (response, routeType) => {
      if (options.sequence !== routeRenderSequence) return false;
      const path = routePath(response, routeType);
      if (path.length < 2) {
        return false;
      }
      new AMap.Polyline({
        map,
        path,
        strokeColor: options.isReturn ? "#c4553d" : "#28725d",
        strokeOpacity: options.isReturn ? 0.9 : 0.78,
        strokeWeight: options.isReturn ? 6 : 5,
        strokeStyle: options.isReturn ? "dashed" : "solid",
        lineJoin: "round",
        lineCap: "round",
        zIndex: options.isReturn ? 55 : 50,
      });
      return true;
    };
    const fallbackToRoad = () => {
      const driving = new AMap.Driving({
        ...common,
        policy: AMap.DrivingPolicy?.LEAST_TIME,
        showTraffic: false,
      });
      driving.search(origin, destination, (status, response) => {
        resolve(status === "complete" && drawResponse(response, "taxi"));
      });
    };
    service.search(origin, destination, (status, response) => {
      if (status === "complete" && drawResponse(response, transport)) {
        resolve(true);
      } else if (transport !== "taxi") {
        fallbackToRoad();
      } else {
        resolve(false);
      }
    });
  });
}

function showMapError(day,message){
  renderFallbackMap(day);const status=document.querySelector("#map-status");status.textContent=message;status.classList.remove("hidden");
}
function renderFallbackMap(day){
  map=null;markers=[];const root=document.querySelector("#map");const routePoints=[day.origin,...day.stops,day.origin];const minLon=Math.min(...routePoints.map(s=>s.longitude)),maxLon=Math.max(...routePoints.map(s=>s.longitude));const minLat=Math.min(...routePoints.map(s=>s.latitude)),maxLat=Math.max(...routePoints.map(s=>s.latitude));
  const points=day.stops.map((stop,index)=>({x:12+((stop.longitude-minLon)/(maxLon-minLon||1))*76,y:82-((stop.latitude-minLat)/(maxLat-minLat||1))*68,stop,index}));
  const home={x:12+((day.origin.longitude-minLon)/(maxLon-minLon||1))*76,y:82-((day.origin.latitude-minLat)/(maxLat-minLat||1))*68};
  const line=[home,...points,home];
  root.innerHTML=`<div class="fallback-map"><svg viewBox="0 0 100 100" preserveAspectRatio="none"><path d="M ${line.map(p=>`${p.x} ${p.y}`).join(" L ")}"/></svg><span class="fallback-home" style="left:${home.x}%;top:${home.y}%">住</span>${points.map(p=>`<button class="fallback-pin" data-index="${p.index}" style="left:${p.x}%;top:${p.y}%"><b>${p.index+1}</b></button>`).join("")}<div class="map-label">贵阳 · 住宿地往返路线</div></div>`;
  root.querySelectorAll(".fallback-pin").forEach(pin=>pin.addEventListener("click", event => {
    event.stopPropagation();
    focusStop(Number(pin.dataset.index));
  }));
  root.querySelector(".fallback-map")?.addEventListener("click", event => {
    if (!event.target.closest(".fallback-pin")) closePoiPopup();
  });
}

function escapeHtml(value) {
  return String(value ?? "").replace(/[&<>"']/g, character => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    '"': "&quot;",
    "'": "&#39;"
  })[character]);
}

renderLodgingDays();
loadPois();
showStep(0);
