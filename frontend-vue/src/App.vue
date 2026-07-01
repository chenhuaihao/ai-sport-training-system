<template>
  <router-view v-if="isBlankLayout" />
  <div v-else class="app-shell" :class="shellClass">
    <AppSidebar />
    <main class="main">
      <AppTopbar />
      <router-view />
    </main>
    <ModalDialog
      :visible="modalVisible"
      :title="modalTitle"
      :body-html="modalBody"
      @close="closeModal"
    />
    <ToastNotification
      :visible="toastVisible"
      :message="toastMessage"
    />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppSidebar from './components/layout/AppSidebar.vue'
import AppTopbar from './components/layout/AppTopbar.vue'
import ModalDialog from './components/common/ModalDialog.vue'
import ToastNotification from './components/common/ToastNotification.vue'
import { useModal } from './composables/useModal.js'
import { useToast } from './composables/useToast.js'
import { useLayout } from './composables/useLayout.js'

const { modalVisible, modalTitle, modalBody, closeModal } = useModal()
const { toastVisible, toastMessage } = useToast()
const { shellClass } = useLayout()
const route = useRoute()
const isBlankLayout = computed(() => route.meta?.layout === 'blank')
</script>
