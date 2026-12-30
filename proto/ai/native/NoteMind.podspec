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
  s.source_files = '*.swift'
  s.pod_target_xcconfig = { 'DEFINES_MODULE' => 'YES' }
end
