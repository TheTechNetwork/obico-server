<template>
  <page-layout>
    <template #content>
      <b-container>
        <b-row>
          <b-col>
            <h2 class="text-center">{{ $t('First Layer Snapshots') }}</h2>
            <p class="my-4">
              {{$t("Help {brandName}'s First Layer AI (codename: Celestrius) learn and improve quickly by telling her what issues exist in each of these snapshots.",{brandName:$syndicateText.brandName})}}
            </p>
            <p class="text-secondary">{{ $t('Why should I do this?') }}</p>
            <p class="text-secondary small">
              {{$t("{brandName}'s First Layer AI is still in her infant time. Just like a human baby, the only way she can learn is to be told by adults what is good and what is bad. By telling her what issues exist in these snapshots, you will help her get better at telling a good first layer apart from a bad one.",{brandName:$syndicateText.brandName})}}
            </p>
            <p class="small">
              <i
                >
                {{ $t("Privacy Notice: By participating in this survey, you grant the {brandName} team members the permission to review all snapshots below.",{brandName:$syndicateText.brandName}) }}
                </i
              >
            </p>
            <h5 class="text-primary mt-4">{{ $t('Earn 3 AI Detection Hours!') }}</h5>
            <p class="text-primary mb-5">
              {{ $t("{name} snapshots were selected from your first layer print. Earn 3 AI Detection Hours by telling us if you see any printing issues with these snapshots!",{name:shots.length}) }}
            </p>
          </b-col>
        </b-row>
        <b-row class="feedback-card">
          <b-col md="8" lg="6">
            <div class="card">
              <loading-overlay :active="loading" :is-full-page="true"></loading-overlay>
              <div v-if="shots.length">
                <div>
                  <div>
                    <shot-carousel v-slot="{ shot, index }" ref="carousel" :shots="shots">
                      <first-layer-shot-card
                        :shot="shot"
                        :shot-index="index"
                        :total-shots="shots.length"
                        @imageUpdated="onImageUpdated"
                        @prev="onPrev"
                        @next="onNext"
                      ></first-layer-shot-card>
                    </shot-carousel>
                  </div>
                  <br />
                  <div class="card-body p-3"></div>
                </div>
              </div>
            </div>
          </b-col>
        </b-row>
      </b-container>
    </template>
  </page-layout>
</template>

<script>
import axios from 'axios'
import urls from '@config/server-urls'
import findIndex from 'lodash/findIndex'
import ShotCarousel from '@src/components/ShotCarousel.vue'
import LoadingOverlay from '@src/components/LoadingOverlay.vue'
import PageLayout from '@src/components/PageLayout'
import FirstLayerShotCard from '@src/components/first-layer-review/FirstLayerShotCard.vue'

export default {
  name: 'FirstLayerInspectionImagePage',
  components: {
    LoadingOverlay,
    FirstLayerShotCard,
    ShotCarousel,
    PageLayout,
  },

  data: function () {
    return {
      shots: [],
      loading: true,
    }
  },
  computed: {},

  mounted() {
    this.fetchData()
  },

  methods: {
    fetchData() {
      const printId = new URLSearchParams(window.location.search).get('print_id')

      axios
        .get(urls.firstLayerInspectionImages(), { params: { print_id: printId } })
        .then((response) => {
          this.shots = response.data.sort((a, b) => a.id - b.id)
        })
        .finally(() => {
          this.loading = false
        })
    },

    onImageUpdated(data) {
      const i = findIndex(this.shots, (shot) => shot.id == data.id)
      this.shots[i] = data
      const { credited_dhs } = data

      if (credited_dhs > 0) {
        this.$swal.Prompt.fire({
          title: `${this.$i18next.t('You just earned 3 AI Detection Hours!')}`,
          html: `<p>${this.$i18next.t("Having more training data is crucial for a better First Layer AI. Thank you!")}</p><p>${this.$i18next.t("You can now close this page")}.</p>`,
          confirmButtonText: `${this.$i18next.t('Okay!')}`,
        })
      }
    },

    onPrev() {
      this.$refs.carousel.prev()
    },

    onNext() {
      this.$refs.carousel.next()
    },
  },
}
</script>

<style lang="sass" scoped>
.prev-btn
  display: inline
  position: absolute
  left: 2%
  top: 40%
  opacity: 0.5

.next-btn
  display: inline
  position: absolute
  right: 2%
  top: 40%
  opacity: 0.5

.feedback-container
  padding-left: 30px
  padding-right: 30px

.cardH
  align-items: center
  justify-content: center
  display: flex
  gap: 5px

.feedback-card
  justify-content: center
</style>
