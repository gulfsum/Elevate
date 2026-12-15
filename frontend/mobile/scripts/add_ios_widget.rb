# Adds the Daily Thought widget extension and the widget plugin to the iOS project, with the shared App Group.
# Run once after `npx cap add ios` (already done in this repository): ruby mobile/scripts/add_ios_widget.rb
require "xcodeproj"

APP_GROUP = "group.com.elevateproject.eunoia"
BUNDLE_ID = "com.elevateproject.eunoia"
root = File.expand_path("../../ios/App", __dir__)
project = Xcodeproj::Project.open(File.join(root, "App.xcodeproj"))
app = project.targets.find { |t| t.name == "App" }
abort "App target not found" unless app
abort "EunoiaWidget already added" if project.targets.any? { |t| t.name == "EunoiaWidget" }

# 1. Plugin + bridge view controller in the App target
app_group = project.main_group.find_subpath("App", false)
%w[EunoiaWidgetPlugin.swift EunoiaBridgeViewController.swift].each do |f|
  ref = app_group.files.find { |x| x.path == f } || app_group.new_reference(f)
  app.add_file_references([ref]) unless app.source_build_phase.files_references.include?(ref)
end

# 2. Entitlements (App Group) for the App
File.write(File.join(root, "App", "App.entitlements"), <<~PLIST)
  <?xml version="1.0" encoding="UTF-8"?>
  <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
  <plist version="1.0"><dict>
    <key>com.apple.security.application-groups</key><array><string>#{APP_GROUP}</string></array>
  </dict></plist>
PLIST
app_group.new_reference("App.entitlements") unless app_group.files.any? { |x| x.path == "App.entitlements" }
app.build_configurations.each { |c| c.build_settings["CODE_SIGN_ENTITLEMENTS"] = "App/App.entitlements" }

# 3. Widget extension target
widget = project.new_target(:app_extension, "EunoiaWidget", :ios, "16.0")
wgroup = project.main_group.new_group("EunoiaWidget", "EunoiaWidget")
swift = wgroup.new_reference("EunoiaThoughtWidget.swift")
widget.add_file_references([swift])
File.write(File.join(root, "EunoiaWidget", "Info.plist"), <<~PLIST)
  <?xml version="1.0" encoding="UTF-8"?>
  <!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
  <plist version="1.0"><dict>
    <key>CFBundleDevelopmentRegion</key><string>$(DEVELOPMENT_LANGUAGE)</string>
    <key>CFBundleDisplayName</key><string>EUNOIA</string>
    <key>CFBundleExecutable</key><string>$(EXECUTABLE_NAME)</string>
    <key>CFBundleIdentifier</key><string>$(PRODUCT_BUNDLE_IDENTIFIER)</string>
    <key>CFBundleInfoDictionaryVersion</key><string>6.0</string>
    <key>CFBundleName</key><string>$(PRODUCT_NAME)</string>
    <key>CFBundlePackageType</key><string>$(PRODUCT_BUNDLE_PACKAGE_TYPE)</string>
    <key>CFBundleShortVersionString</key><string>$(MARKETING_VERSION)</string>
    <key>CFBundleVersion</key><string>$(CURRENT_PROJECT_VERSION)</string>
    <key>NSExtension</key><dict>
      <key>NSExtensionPointIdentifier</key><string>com.apple.widgetkit-extension</string>
    </dict>
  </dict></plist>
PLIST
File.write(File.join(root, "EunoiaWidget", "EunoiaWidget.entitlements"), File.read(File.join(root, "App", "App.entitlements")))
wgroup.new_reference("Info.plist")
wgroup.new_reference("EunoiaWidget.entitlements")
%w[WidgetKit SwiftUI].each { |fw| widget.add_system_framework(fw) }
widget.build_configurations.each do |c|
  s = c.build_settings
  s["PRODUCT_BUNDLE_IDENTIFIER"] = "#{BUNDLE_ID}.EunoiaWidget"
  s["PRODUCT_NAME"] = "$(TARGET_NAME)"
  s["INFOPLIST_FILE"] = "EunoiaWidget/Info.plist"
  s["CODE_SIGN_ENTITLEMENTS"] = "EunoiaWidget/EunoiaWidget.entitlements"
  s["SWIFT_VERSION"] = "5.0"
  s["TARGETED_DEVICE_FAMILY"] = "1,2"
  s["IPHONEOS_DEPLOYMENT_TARGET"] = "16.0"
  s["SKIP_INSTALL"] = "YES"
  s["LD_RUNPATH_SEARCH_PATHS"] = "$(inherited) @executable_path/Frameworks @executable_path/../../Frameworks"
  s["MARKETING_VERSION"] = "1.0"
  s["CURRENT_PROJECT_VERSION"] = "1"
  s["CODE_SIGN_STYLE"] = "Automatic"
  s["ASSETCATALOG_COMPILER_GLOBAL_ACCENT_COLOR_NAME"] = "AccentColor"
end

# 4. Embed the extension in the app
app.add_dependency(widget)
embed = app.copy_files_build_phases.find { |p| p.name == "Embed Foundation Extensions" } || app.new_copy_files_build_phase("Embed Foundation Extensions")
embed.symbol_dst_subfolder_spec = :plug_ins
bf = embed.add_file_reference(widget.product_reference, true)
bf.settings = { "ATTRIBUTES" => ["RemoveHeadersOnCopy"] }

project.save
puts "Added EunoiaWidget extension, App Group #{APP_GROUP}, and the widget plugin."
