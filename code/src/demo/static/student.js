const $ = selector => document.querySelector(selector);
const searchForm = $('#searchForm');
const score = $('#score');
const result = $('#gradeResult');
let timer;

function notice(message) {
  clearTimeout(timer);
  $('#notice').textContent = message;
  $('#notice').hidden = false;
  timer = setTimeout(() => $('#notice').hidden = true, 3000);
}

async function api(url, body) {
  const options = body ? {
    method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
  } : {};
  let response, data;
  try {
    response = await fetch(url, {...options, cache: 'no-store'});
    data = await response.json();
  } catch {
    throw new Error('无法连接学生服务，请检查服务是否已启动。');
  }
  if (!response.ok) {
    const error = new Error(data.message || data.grade || '请求失败');
    error.status = response.status;
    throw error;
  }
  return data;
}

function openDialog(id) {
  const dialog = $(id);
  dialog.querySelector('form').reset();
  dialog.querySelector('[role=alert]').hidden = true;
  dialog.showModal();
}

document.querySelectorAll('[data-close]').forEach(button => {
  button.onclick = () => button.closest('dialog').close();
});

function onSubmit(selector, action) {
  $(selector).onsubmit = async event => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('[type=submit]');
    const alert = form.querySelector('[role=alert]');
    if (alert) alert.hidden = true;
    button.disabled = true;
    try {
      await action(form);
    } catch (error) {
      if (alert) {
        alert.textContent = error.message;
        alert.hidden = false;
      } else notice(error.message);
    } finally {
      button.disabled = false;
    }
  };
}

$('#signin')?.addEventListener('click', () => openDialog('#loginDialog'));
onSubmit('#loginForm', async form => {
  await api('/login', Object.fromEntries(new FormData(form)));
  location.reload();
});
$('#logout')?.addEventListener('click', async () => {
  try {
    await api('/logout', {});
    location.reload();
  } catch (error) { notice(error.message); }
});

function showStudents(students, filtered) {
  const roster = $('#roster');
  roster.replaceChildren();
  for (const student of students) {
    const row = $('#studentRow').content.cloneNode(true);
    row.querySelector('td').textContent = student.id;
    row.querySelector('.avatar').textContent = Array.from(student.name)[0];
    row.querySelector('.avatar + span').textContent = student.name;
    row.querySelector('button').onclick = () => {
      $('#removeForm').dataset.sid = student.id;
      $('#removeText').textContent = `确定从名册中删除 ${student.name}（学号 ${student.id}）吗？`;
      openDialog('#removeDialog');
    };
    roster.append(row);
  }
  $('#empty').hidden = students.length > 0;
  $('#empty').textContent = filtered ? '未找到该学号，请检查后再查询。' : '名册为空，请添加学生。';
  $('#summary').textContent = filtered ? `找到 ${students.length} 名学生` : `共 ${students.length} 名学生`;
  $('#all').hidden = !filtered;
}

let requestId = 0;
async function loadStudents(sid = '') {
  const current = ++requestId;
  if (!sid) searchForm.reset();
  try {
    const students = sid ? [await api('/student/query?id=' + encodeURIComponent(sid))] : await api('/students');
    if (current === requestId) showStudents(students, Boolean(sid));
  } catch (error) {
    if (current !== requestId) return;
    if (sid && error.status === 404) showStudents([], true);
    else notice(error.message);
  }
}

onSubmit('#searchForm', form => loadStudents(form.elements.sid.value.trim()));
$('#all').onclick = $('#reload').onclick = () => loadStudents();
$('#newStudent').onclick = () => openDialog('#studentDialog');
onSubmit('#studentForm', async form => {
  const id = form.elements.sid.value.trim();
  const name = form.elements.studentName.value.trim();
  await api('/student/add', {id, name});
  $('#studentDialog').close();
  notice('已添加学生 ' + name);
  await loadStudents();
});
onSubmit('#removeForm', async form => {
  await api('/student/delete', {id: form.dataset.sid});
  $('#removeDialog').close();
  notice('学生已删除');
  await loadStudents();
});

const hint = result.textContent;
score.oninput = () => {
  result.className = '';
  result.textContent = hint;
};
onSubmit('#gradeForm', async () => {
  const value = score.valueAsNumber;
  const data = await api('/grade', {score: value});
  if (score.valueAsNumber !== value) return;
  result.className = data.grade === '不及格' ? 'failed' : 'passed';
  result.textContent = value + ' 分 · ' + data.grade;
});
loadStudents();
