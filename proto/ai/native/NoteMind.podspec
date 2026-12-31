Pod::Spec.new do |s|
  s.name = 'NoteMind'
  s.version = '0.1.0'
  s.summary = 'On-device model bridge for the noteonce prototype'
  s.homepage = 'https://github.com/pcedison/noteonce-app'
  s.license = 'Proprietary'
  s.author = 'NoteOnce'
  s.source = { :git => 'https://github.com/pcedison/noteonce-app.git' }
  s.platform = :ios, '16.0'
  s.swift_version = '5.9'
  s.static_framework = true
  s.dependency 'ExpoModulesCore'
  s.weak_frameworks = 'FoundationModels'
  s.source_files = '*.{swift,h,m}'
  s.public_header_files = 'NoteTinyASR.h'
  s.frameworks = 'AVFoundation', 'Speech'
  s.pod_target_xcconfig = { 'DEFINES_MODULE' => 'YES' }
  # TinyASR 的程式庫和中文模型由 proto/ai/voice/build.sh 另外準備。沒放進來時照樣能編，只是語音試用少一邊。
  if File.exist?(File.join(__dir__, 'TinyASR.xcframework'))
    s.project_header_files = 'tinyasr.h'
    s.vendored_frameworks = 'TinyASR.xcframework'
    s.resources = ['zh.tzf', 'silero_vad.onnx', 'TinyASR-LICENSE.txt']
    s.pod_target_xcconfig = { 'DEFINES_MODULE' => 'YES', 'GCC_PREPROCESSOR_DEFINITIONS' => '$(inherited) NOTE_TINYASR=1' }
  end
end
