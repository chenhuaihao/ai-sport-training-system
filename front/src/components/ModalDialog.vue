<template>
  <div>
    <!-- 遮罩层 -->
    <div v-if="visible" class="modal-overlay" @click.self="$emit('close')" />
    <!-- 弹窗 -->
    <el-dialog
      :visible.sync="visible"
      :title="title"
      :width="width"
      :close-on-click-modal="false"
      :before-close="() => $emit('close')"
      :append-to-body="false"
    >
      <slot />
      <span v-if="$slots.footer" slot="footer">
        <slot name="footer" />
      </span>
    </el-dialog>
  </div>
</template>

<script>
export default {
  name: 'ModalDialog',
  props: {
    visible: { type: Boolean, default: false },
    title: { type: String, default: '提示' },
    width: { type: String, default: '520px' }
  }
}
</script>
