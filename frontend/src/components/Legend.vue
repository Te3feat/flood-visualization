<template>
  <div class="legend" v-if="visible">
    <h4>水深分级</h4>
    <div class="legend-item">
      <span class="color-box" style="background: #87CEEB;"></span>
      <span>0-1m</span>
    </div>
    <div class="legend-item">
      <span class="color-box" style="background: #00BFFF;"></span>
      <span>1-3m</span>
    </div>
    <div class="legend-item">
      <span class="color-box" style="background: #0000CD;"></span>
      <span>3-5m</span>
    </div>
    <div class="legend-item">
      <span class="color-box" style="background: #000080;"></span>
      <span>>5m</span>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const visible = ref(true)

const hide = () => {
  visible.value = false
}

const show = () => {
  visible.value = true
}

defineExpose({
  hide,
  show
})
</script>

<style scoped>
.legend {
  position: absolute;
  bottom: 30px;
  right: 30px;
  background: rgba(255,255,255,0.9);
  padding: 15px;
  border-radius: 4px;
  box-shadow: 0 2px 4px rgba(0,0,0,0.2);
  z-index: 100;
}
.legend h4 {
  margin: 0 0 10px 0;
}
.legend-item {
  display: flex;
  align-items: center;
  margin: 5px 0;
}
.color-box {
  display: inline-block;
  width: 20px;
  height: 15px;
  margin-right: 8px;
}
</style>
