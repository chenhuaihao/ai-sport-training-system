<template>
  <section class="page-stack">
    <div class="panel page-hero compact">
      <div>
        <p class="eyebrow">Teacher Console</p>
        <h3>学生管理</h3>
        <p>支持搜索、分页、新增、编辑、删除，和任务 4 文档的教师端学生管理页面对应。</p>
      </div>
      <button class="primary" @click="openCreateModal">新增学生</button>
    </div>

    <div class="panel">
      <div class="panel-title">
        <h3>学生信息</h3>
        <span>Student CRUD</span>
      </div>
      <div class="toolbar wrap">
        <input v-model="keyword" placeholder="搜索学生姓名 / 学号" @keyup.enter="reloadFirstPage" />
        <button class="ghost" @click="reloadFirstPage">搜索</button>
        <button class="ghost" @click="resetFilters">重置</button>
      </div>

      <div class="table-wrap">
        <table>
          <thead>
            <tr>
              <th>学号</th>
              <th>姓名</th>
              <th>性别</th>
              <th>年龄</th>
              <th>身高</th>
              <th>体重</th>
              <th>创建时间</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="student in students" :key="student.id">
              <td>{{ student.uid }}</td>
              <td>{{ student.name }}</td>
              <td>{{ student.sex }}</td>
              <td>{{ student.age }}</td>
              <td>{{ student.height }} cm</td>
              <td>{{ student.weight }} kg</td>
              <td>{{ student.createdAt }}</td>
              <td>
                <div class="actions">
                  <button class="tiny primary" @click="openEditModal(student)">编辑</button>
                  <button class="tiny danger" @click="removeStudent(student)">删除</button>
                </div>
              </td>
            </tr>
            <tr v-if="students.length === 0">
              <td colspan="8" style="text-align:center;color:var(--muted)">暂无学生数据</td>
            </tr>
          </tbody>
        </table>
      </div>

      <PaginationBar :page="page" :page-size="pageSize" :total="total" @update:page="changePage" />
    </div>

    <ModalDialog :visible="formVisible" :title="editing ? '编辑学生' : '新增学生'" @close="closeModal">
      <form class="upload-form" @submit.prevent="submitStudent">
        <label>学号 <input v-model.trim="form.uid" :disabled="editing" required /></label>
        <label>姓名 <input v-model.trim="form.name" required /></label>
        <label>
          性别
          <select v-model="form.sex">
            <option value="男">男</option>
            <option value="女">女</option>
          </select>
        </label>
        <label>年龄 <input v-model.trim="form.age" required /></label>
        <label>身高 <input v-model.trim="form.height" required /></label>
        <label>体重 <input v-model.trim="form.weight" required /></label>
        <button class="primary" type="submit">{{ editing ? '保存修改' : '确认新增' }}</button>
      </form>
    </ModalDialog>
  </section>
</template>

<script setup>
import { reactive, ref, watch } from 'vue'
import { requestData, requestJson } from '../composables/useApi.js'
import { useToast } from '../composables/useToast.js'
import ModalDialog from '../components/common/ModalDialog.vue'
import PaginationBar from '../components/common/PaginationBar.vue'

const { showToast } = useToast()

const keyword = ref('')
const page = ref(1)
const pageSize = 8
const total = ref(0)
const students = ref([])
const formVisible = ref(false)
const editing = ref(false)
const form = reactive({
  uid: '',
  name: '',
  sex: '男',
  age: '20',
  height: '170',
  weight: '65',
})

async function loadStudents() {
  const params = new URLSearchParams({
    keyword: keyword.value.trim(),
    page: String(page.value),
    pageSize: String(pageSize),
  })
  const result = await requestData(`/api/students?${params.toString()}`)
  students.value = result.rows || []
  total.value = Number(result.total || 0)
}

function resetForm() {
  form.uid = ''
  form.name = ''
  form.sex = '男'
  form.age = '20'
  form.height = '170'
  form.weight = '65'
}

function openCreateModal() {
  editing.value = false
  resetForm()
  formVisible.value = true
}

function openEditModal(student) {
  editing.value = true
  form.uid = student.uid
  form.name = student.name
  form.sex = student.sex
  form.age = student.age
  form.height = student.height
  form.weight = student.weight
  formVisible.value = true
}

function closeModal() {
  formVisible.value = false
  resetForm()
}

async function submitStudent() {
  const payload = {
    uid: form.uid,
    name: form.name,
    sex: form.sex,
    age: form.age,
    height: form.height,
    weight: form.weight,
  }
  if (editing.value) {
    await requestJson('/api/students', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
    showToast('学生信息已更新')
  } else {
    await requestJson('/api/students', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    })
    showToast('学生已新增')
    page.value = 1
  }
  closeModal()
  await loadStudents()
}

async function removeStudent(student) {
  if (!confirm(`确定删除学生 ${student.name}（${student.uid}）吗？`)) return
  await requestJson(`/api/students?uid=${encodeURIComponent(student.uid)}`, { method: 'DELETE' })
  showToast('学生已删除')
  if (students.value.length === 1 && page.value > 1) {
    page.value -= 1
  }
  await loadStudents()
}

function reloadFirstPage() {
  page.value = 1
  loadStudents()
}

function resetFilters() {
  keyword.value = ''
  page.value = 1
  loadStudents()
}

function changePage(nextPage) {
  page.value = nextPage
}

watch(page, loadStudents)

loadStudents()
</script>
