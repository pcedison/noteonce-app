package expo.modules.notequery

import com.google.mlkit.genai.common.FeatureStatus
import com.google.mlkit.genai.prompt.Generation
import expo.modules.kotlin.modules.Module
import expo.modules.kotlin.modules.ModuleDefinition
import expo.modules.kotlin.functions.Coroutine
import kotlinx.coroutines.withTimeoutOrNull

class NoteQueryModule : Module() {
  override fun definition() = ModuleDefinition {
    Name("NoteQuery")
    AsyncFunction("status") Coroutine { ->
      if (android.os.Build.VERSION.SDK_INT < 31) "unsupported" else {
        withTimeoutOrNull(4500L) {
          val model = Generation.getClient()
          try {
            if (model.checkStatus() == FeatureStatus.AVAILABLE) "nano" else "notReady"
          } finally {
            model.close()
          }
        } ?: "notReady"
      }
    }
    AsyncFunction("parse") Coroutine { input: String ->
      if (input.length > 900 || android.os.Build.VERSION.SDK_INT < 31) "" else {
        withTimeoutOrNull(12000L) {
          val model = Generation.getClient()
          try {
            if (model.checkStatus() == FeatureStatus.AVAILABLE) {
              model.generateContent(input).candidates.firstOrNull()?.text.orEmpty()
            } else ""
          } finally {
            model.close()
          }
        } ?: ""
      }
    }
  }
}
