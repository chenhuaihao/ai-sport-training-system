<template>
  <div class="stu-manage">
    <div class="toolbar">
      <el-input
        v-model="keyword"
        placeholder="搜索学号 / 姓名"
        prefix-icon="el-icon-search"
        clearable
        style="width:200px"
        @keyup.enter.native="search"
        @clear="search"
      />
      <el-button type="primary" @click="search">搜索</el-button>
      <el-button type="success" @click="openAdd">新增学生</el-button>
    </div>

    <el-table :data="list" border stripe style="width:100%" v-loading="loading">
      <el-table-column prop="uid" label="学号" width="120" />
      <el-table-column prop="name" label="姓名" width="100" />
      <el-table-column prop="sex" label="性别" width="60" />
      <el-table-column prop="age" label="年龄" width="60" />
      <el-table-column prop="height" label="身高(cm)" width="90" />
      <el-table-column prop="weight" label="体重(kg)" width="90" />
      <el-table-column prop="createdAt" label="创建时间" min-width="160" />
      <el-table-column label="操作" width="160" fixed="right">
        <template slot-scope="{ row }">
          <el-button size="mini" type="primary" plain @click="openEdit(row)">编辑</el-button>
          <el-button size="mini" type="danger" plain @click="doDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <el-pagination
      :current-page="page"
      :page-size="pageSize"
      :total="total"
      layout="total, prev, pager, next"
      background
      small
      style="margin-top:16px;text-align:right"
      @current-change="onPageChange"
    />

    <!-- 新增/编辑弹窗 -->
    <el-dialog
      :title="editMode === 'add' ? '新增学生' : '编辑学生'"
      :visible.sync="dialogVisible"
      width="500px"
      :close-on-click-modal="false"
    >
      <el-form ref="form" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="学号" prop="uid">
          <el-input v-model="form.uid" :disabled="editMode === 'edit'" />
        </el-form-item>
        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" />
        </el-form-item>
        <el-form-item label="性别" prop="sex">
          <el-radio-group v-model="form.sex">
            <el-radio label="男">男</el-radio>
            <el-radio label="女">女</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="年龄" prop="age">
          <el-input-number v-model="form.age" :min="6" :max="60" />
        </el-form-item>
        <el-form-item label="身高(cm)" prop="height">
          <el-input-number v-model="form.height" :min="100" :max="220" />
        </el-form-item>
        <el-form-item label="体重(kg)" prop="weight">
          <el-input-number v-model="form.weight" :min="20" :max="150" :step="0.5" />
        </el-form-item>
      </el-form>
      <span slot="footer">
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="doSave">{{ saving ? '保存中...' : '保存' }}</el-button>
      </span>
    </el-dialog>
  </div>
</template>

<script>
import { studentListApi, studentAddApi, studentEditApi, studentDelApi } from '@/request/api'

export default {
  name: 'StuManage',
  data () {
    return {
      keyword: '',
      list: [],
      page: 1,
      pageSize: 10,
      total: 0,
      loading: false,
      dialogVisible: false,
      editMode: 'add',
      saving: false,
      form: { uid: '', name: '', sex: '男', age: 20, height: 170, weight: 65 },
      rules: {
        uid: [{ required: true, message: '请输入学号', trigger: 'blur' }],
        name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
        sex: [{ required: true, message: '请选择性别', trigger: 'change' }]
      }
    }
  },
  created () {
    this.load()
  },
  methods: {
    async load () {
      this.loading = true
      try {
        const res = await studentListApi({ keyword: this.keyword, page: this.page, pageSize: this.pageSize })
        if (res.data) {
          this.list = res.data.list || res.data.rows || []
          this.total = res.data.total || 0
        }
      } catch (e) { /* handled */ } finally { this.loading = false }
    },
    search () {
      this.page = 1
      this.load()
    },
    onPageChange (p) {
      this.page = p
      this.load()
    },
    openAdd () {
      this.editMode = 'add'
      this.form = { uid: '', name: '', sex: '男', age: 20, height: 170, weight: 65 }
      this.dialogVisible = true
      this.$nextTick(() => this.$refs.form && this.$refs.form.clearValidate())
    },
    openEdit (row) {
      this.editMode = 'edit'
      this.form = { ...row }
      this.dialogVisible = true
      this.$nextTick(() => this.$refs.form && this.$refs.form.clearValidate())
    },
    doSave () {
      this.$refs.form.validate(async valid => {
        if (!valid) return
        this.saving = true
        try {
          if (this.editMode === 'add') {
            await studentAddApi(this.form)
            this.$message.success('新增成功')
          } else {
            await studentEditApi(this.form)
            this.$message.success('修改成功')
          }
          this.dialogVisible = false
          this.load()
        } catch (e) { /* handled */ } finally { this.saving = false }
      })
    },
    doDelete (row) {
      this.$confirm(`确认删除学生「${row.name}」？此操作不可恢复。`, '警告', {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }).then(async () => {
        await studentDelApi({ uid: row.uid })
        this.$message.success('删除成功')
        this.load()
      }).catch(() => {})
    }
  }
}
</script>

<style scoped>
.toolbar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
  align-items: center;
}
</style>
