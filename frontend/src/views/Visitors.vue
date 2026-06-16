<template>
  <div>
    <el-row justify="space-between" class="mb-4">
      <el-select v-model="filter.status" placeholder="状态" clearable style="width: 140px" @change="load">
        <el-option label="待审批" value="pending" />
        <el-option label="已批准" value="approved" />
        <el-option label="已拒绝" value="rejected" />
        <el-option label="已撤销" value="cancelled" />
        <el-option label="已签到" value="checked_in" />
        <el-option label="已签离" value="checked_out" />
      </el-select>
      <el-button type="primary" @click="openCreateDialog" :icon="Plus">访客预约</el-button>
    </el-row>
    <el-table :data="visitors" border v-loading="loading">
      <el-table-column prop="visitor_name" label="访客姓名" />
      <el-table-column prop="visitor_phone" label="电话" />
      <el-table-column prop="house.owner_name" label="拜访业主" />
      <el-table-column prop="visit_date" label="到访时间">
        <template #default="{ row }">{{ formatDate(row.visit_date) }}</template>
      </el-table-column>
      <el-table-column prop="visit_purpose" label="到访事由" />
      <el-table-column prop="rejection_reason" label="拒绝原因" v-if="hasRejectedRecords">
        <template #default="{ row }">
          <el-tag v-if="row.rejection_reason" type="danger" size="small" effect="plain">{{ row.rejection_reason }}</el-tag>
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }"><el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag></template>
      </el-table-column>
      <el-table-column label="操作" width="300">
        <template #default="{ row }">
          <template v-if="isStaff">
            <el-button v-if="row.status === 'pending'" type="primary" size="small" @click="approve(row)">批准</el-button>
            <el-button v-if="row.status === 'pending'" type="danger" size="small" @click="openRejectDialog(row)">拒绝</el-button>
            <el-button v-if="row.status === 'approved'" type="success" size="small" @click="checkin(row)">签到</el-button>
            <el-button v-if="row.status === 'checked_in'" size="small" @click="checkout(row)">签离</el-button>
          </template>
          <template v-if="isOwner">
            <el-button v-if="row.status === 'rejected'" type="primary" size="small" @click="openResubmitDialog(row)">重新提交</el-button>
            <el-button v-if="row.status === 'pending' || row.status === 'rejected'" type="info" size="small" @click="cancel(row)">撤销</el-button>
          </template>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="createDialogVisible" title="访客预约" width="500px">
      <el-form :model="form" label-width="80px" :rules="rules" ref="formRef">
        <el-form-item label="小区" prop="community_id">
          <el-select v-model="form.community_id" style="width: 100%" @change="onCommunityChange">
            <el-option v-for="c in communities" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="房屋" prop="house_id">
          <el-select v-model="form.house_id" style="width: 100%">
            <el-option v-for="h in houseList" :key="h.id" :label="h.room_no + ' - ' + h.owner_name" :value="h.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="姓名" prop="visitor_name">
          <el-input v-model="form.visitor_name" />
        </el-form-item>
        <el-form-item label="电话">
          <el-input v-model="form.visitor_phone" />
        </el-form-item>
        <el-form-item label="到访时间" prop="visit_date">
          <el-date-picker v-model="form.visit_date" type="datetime" style="width: 100%" />
        </el-form-item>
        <el-form-item label="到访事由" prop="visit_purpose">
          <el-input v-model="form.visit_purpose" placeholder="请填写到访事由" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitCreate">确定</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="rejectDialogVisible" title="拒绝访客预约" width="400px">
      <el-form :model="rejectForm" label-width="80px" :rules="rejectRules" ref="rejectFormRef">
        <el-form-item label="拒绝原因" prop="rejection_reason">
          <el-input v-model="rejectForm.rejection_reason" type="textarea" :rows="3" placeholder="请填写拒绝原因" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rejectDialogVisible = false">取消</el-button>
        <el-button type="danger" @click="submitReject">确认拒绝</el-button>
      </template>
    </el-dialog>

    <el-dialog v-model="resubmitDialogVisible" title="重新提交预约" width="500px">
      <el-form :model="resubmitForm" label-width="80px" :rules="resubmitRules" ref="resubmitFormRef">
        <el-form-item label="小区" prop="community_id">
          <el-select v-model="resubmitForm.community_id" style="width: 100%" @change="onResubmitCommunityChange">
            <el-option v-for="c in communities" :key="c.id" :label="c.name" :value="c.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="房屋" prop="house_id">
          <el-select v-model="resubmitForm.house_id" style="width: 100%">
            <el-option v-for="h in resubmitHouseList" :key="h.id" :label="h.room_no + ' - ' + h.owner_name" :value="h.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="姓名" prop="visitor_name">
          <el-input v-model="resubmitForm.visitor_name" />
        </el-form-item>
        <el-form-item label="电话">
          <el-input v-model="resubmitForm.visitor_phone" />
        </el-form-item>
        <el-form-item label="到访时间" prop="visit_date">
          <el-date-picker v-model="resubmitForm.visit_date" type="datetime" style="width: 100%" />
        </el-form-item>
        <el-form-item label="到访事由" prop="visit_purpose">
          <el-input v-model="resubmitForm.visit_purpose" placeholder="请填写到访事由" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="resubmitDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submitResubmit">重新提交</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, watch, computed } from 'vue'
import { Plus } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import request from '../api/request.js'
import { useUserStore } from '../stores/user.js'

const userStore = useUserStore()
const loading = ref(false)
const visitors = ref([])
const communities = ref([])
const houseList = ref([])
const resubmitHouseList = ref([])
const filter = ref({ status: '' })

const createDialogVisible = ref(false)
const rejectDialogVisible = ref(false)
const resubmitDialogVisible = ref(false)

const formRef = ref(null)
const rejectFormRef = ref(null)
const resubmitFormRef = ref(null)

const currentRow = ref(null)

const form = ref({
  community_id: '',
  house_id: '',
  visitor_name: '',
  visitor_phone: '',
  visit_date: '',
  visit_purpose: ''
})

const rejectForm = ref({
  rejection_reason: ''
})

const resubmitForm = ref({
  community_id: '',
  house_id: '',
  visitor_name: '',
  visitor_phone: '',
  visit_date: '',
  visit_purpose: ''
})

const isStaff = computed(() => ['admin', 'manager', 'staff'].includes(userStore.userInfo?.role))
const isOwner = computed(() => userStore.userInfo?.role === 'owner')

const hasRejectedRecords = computed(() => visitors.value.some(v => v.rejection_reason))

const rules = {
  community_id: [{ required: true, message: '请选择小区', trigger: 'change' }],
  house_id: [{ required: true, message: '请选择房屋', trigger: 'change' }],
  visitor_name: [{ required: true, message: '请填写访客姓名', trigger: 'blur' }],
  visit_date: [{ required: true, message: '请选择到访时间', trigger: 'change' }],
  visit_purpose: [{ required: true, message: '请填写到访事由', trigger: 'blur' }]
}

const rejectRules = {
  rejection_reason: [{ required: true, message: '请填写拒绝原因', trigger: 'blur' }]
}

const resubmitRules = {
  community_id: [{ required: true, message: '请选择小区', trigger: 'change' }],
  house_id: [{ required: true, message: '请选择房屋', trigger: 'change' }],
  visitor_name: [{ required: true, message: '请填写访客姓名', trigger: 'blur' }],
  visit_date: [{ required: true, message: '请选择到访时间', trigger: 'change' }],
  visit_purpose: [{ required: true, message: '请填写到访事由', trigger: 'blur' }]
}

function statusLabel(s) {
  return {
    pending: '待审批',
    approved: '已批准',
    rejected: '已拒绝',
    cancelled: '已撤销',
    checked_in: '已签到',
    checked_out: '已签离'
  }[s] || s
}

function statusType(s) {
  return {
    pending: 'warning',
    approved: 'success',
    rejected: 'danger',
    cancelled: 'info',
    checked_in: 'primary',
    checked_out: 'info'
  }[s] || ''
}

function formatDate(d) {
  if (!d) return '-'
  return new Date(d).toLocaleString()
}

function resetForm() {
  form.value = {
    community_id: '',
    house_id: '',
    visitor_name: '',
    visitor_phone: '',
    visit_date: '',
    visit_purpose: ''
  }
  formRef.value?.resetFields()
}

function resetRejectForm() {
  rejectForm.value = { rejection_reason: '' }
  rejectFormRef.value?.resetFields()
}

function resetResubmitForm() {
  resubmitForm.value = {
    community_id: '',
    house_id: '',
    visitor_name: '',
    visitor_phone: '',
    visit_date: '',
    visit_purpose: ''
  }
  resubmitFormRef.value?.resetFields()
}

async function load() {
  loading.value = true
  const params = {}
  if (filter.value.status) params.status = filter.value.status
  visitors.value = await request.get('/visitors', { params })
  loading.value = false
}

function openCreateDialog() {
  resetForm()
  createDialogVisible.value = true
}

async function onCommunityChange(val) {
  if (val) {
    houseList.value = await request.get(`/communities/${val}/houses`)
  } else {
    houseList.value = []
  }
}

async function onResubmitCommunityChange(val) {
  if (val) {
    resubmitHouseList.value = await request.get(`/communities/${val}/houses`)
  } else {
    resubmitHouseList.value = []
  }
}

async function submitCreate() {
  if (!formRef.value) return
  await formRef.value.validate()
  await request.post('/visitors', form.value)
  ElMessage.success('预约成功')
  createDialogVisible.value = false
  load()
}

async function approve(row) {
  await ElMessageBox.confirm('确定批准该访客预约吗？', '确认', { type: 'warning' })
  await request.post(`/visitors/${row.id}/approve`)
  ElMessage.success('已批准')
  load()
}

function openRejectDialog(row) {
  currentRow.value = row
  resetRejectForm()
  rejectDialogVisible.value = true
}

async function submitReject() {
  if (!rejectFormRef.value || !currentRow.value) return
  await rejectFormRef.value.validate()
  await request.post(`/visitors/${currentRow.value.id}/reject`, rejectForm.value)
  ElMessage.success('已拒绝')
  rejectDialogVisible.value = false
  load()
}

function openResubmitDialog(row) {
  currentRow.value = row
  resetResubmitForm()
  resubmitForm.value = {
    community_id: row.community_id,
    house_id: row.house_id,
    visitor_name: row.visitor_name,
    visitor_phone: row.visitor_phone || '',
    visit_date: row.visit_date,
    visit_purpose: row.visit_purpose
  }
  onResubmitCommunityChange(row.community_id)
  resubmitDialogVisible.value = true
}

async function submitResubmit() {
  if (!resubmitFormRef.value || !currentRow.value) return
  await resubmitFormRef.value.validate()
  const updateData = {}
  if (resubmitForm.value.community_id !== currentRow.value.community_id) {
    updateData.community_id = resubmitForm.value.community_id
  }
  if (resubmitForm.value.house_id !== currentRow.value.house_id) {
    updateData.house_id = resubmitForm.value.house_id
  }
  if (resubmitForm.value.visitor_name !== currentRow.value.visitor_name) {
    updateData.visitor_name = resubmitForm.value.visitor_name
  }
  if (resubmitForm.value.visitor_phone !== currentRow.value.visitor_phone) {
    updateData.visitor_phone = resubmitForm.value.visitor_phone
  }
  if (resubmitForm.value.visit_date !== currentRow.value.visit_date) {
    updateData.visit_date = resubmitForm.value.visit_date
  }
  if (resubmitForm.value.visit_purpose !== currentRow.value.visit_purpose) {
    updateData.visit_purpose = resubmitForm.value.visit_purpose
  }
  await request.post(`/visitors/${currentRow.value.id}/resubmit`, updateData)
  ElMessage.success('已重新提交')
  resubmitDialogVisible.value = false
  load()
}

async function cancel(row) {
  await ElMessageBox.confirm('确定撤销该访客预约吗？', '确认', { type: 'warning' })
  await request.post(`/visitors/${row.id}/cancel`)
  ElMessage.success('已撤销')
  load()
}

async function checkin(row) {
  try {
    await request.post(`/visitors/${row.id}/checkin`)
    ElMessage.success('已签到')
    load()
  } catch (error) {
    ElMessage.error(error.response?.data?.detail || '签到失败')
  }
}

async function checkout(row) {
  await request.post(`/visitors/${row.id}/checkout`)
  ElMessage.success('已签离')
  load()
}

onMounted(async () => {
  communities.value = await request.get('/communities')
  load()
})
</script>
