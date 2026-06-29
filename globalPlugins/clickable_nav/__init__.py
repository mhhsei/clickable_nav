import globalPluginHandler
import api
import ui
import textInfos
import controlTypes
from scriptHandler import script
from logHandler import log

# For translation
try:
	from languageHandler import getTranslation
	_ = getTranslation("clickable_nav")
except:
	_ = lambda x: x

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
	
	def __init__(self):
		super().__init__()
		log.info("ClickableNav: Plugin initialized (Version 1.5)")

	@script(
		description=_("Jumps to the next clickable element"),
		gesture="kb:z"
	)
	def script_nextClickable(self, gesture):
		self._do_jump("next", gesture)

	@script(
		description=_("Jumps to the previous clickable element"),
		gesture="kb:shift+z"
	)
	def script_prevClickable(self, gesture):
		self._do_jump("previous", gesture)

	@script(
		description=_("Reports attributes of the current element (Diagnostic)"),
		gesture="kb:nvda+shift+z"
	)
	def script_reportAttributes(self, gesture):
		vbuf = getattr(api.getFocusObject(), 'treeInterceptor', None)
		if not vbuf or not vbuf.isAlive:
			ui.message("Not in Browse Mode")
			return
		
		info = vbuf.selection
		# Get control field attributes at caret
		try:
			attrs = info.getControlFieldAttributes()
			# Format attributes for display/log
			attr_str = ", ".join([f"{k}={v}" for k, v in attrs.items()])
			log.info(f"ClickableNav Diagnostic: Caret Attributes: {attr_str}")
			
			# Check for clickable state
			states = attrs.get("states", set())
			is_clickable = controlTypes.State.CLICKABLE in states
			
			ui.message(f"Clickable: {is_clickable}. Check log for details.")
		except Exception as e:
			log.error(f"ClickableNav Diagnostic failed: {e}", exc_info=True)
			ui.message("Diagnostic failed")

	def _do_jump(self, direction, gesture):
		vbuf = getattr(api.getFocusObject(), 'treeInterceptor', None)
		if not vbuf:
			vbuf = getattr(self, 'activeTreeInterceptor', None)
		
		if not vbuf or not vbuf.isAlive:
			return gesture.send()

		if getattr(vbuf, 'passThrough', False):
			return gesture.send()

		# Refined search: Look for the CLICKABLE state or specific clickable attributes
		# We use the integer value of the state as it's stored in the buffer's 'states' attribute
		from virtualBuffers import VBufStorage_findMatch_word, VBufStorage_findMatch_notEmpty
		
		clickable_state_val = str(controlTypes.State.CLICKABLE.value)
		
		# Define search options focused only on "clickability"
		# This is the "First Version of 1.5" that includes IAccessibleAction_click
		search_options = [
			# 1. Elements with the CLICKABLE state in their 'states' attribute
			{"states": [VBufStorage_findMatch_word(clickable_state_val)]},
			# 2. Elements with an explicit 'clickable' attribute
			{"clickable": ["1", "true", "True"]},
			# 3. Elements with an IAccessible click action
			{"IAccessibleAction_click": [VBufStorage_findMatch_notEmpty]}
		]
		
		try:
			info = vbuf.selection
			
			# Try modern API (NVDA 2025.1+)
			try:
				it = vbuf._iterNodesByAttribs(search_options, direction=direction, pos=info)
				item = next(it)
				item.moveTo()
				item.report()
				return
				
			except (TypeError, AttributeError):
				# Fallback for older NVDA versions
				it = vbuf._iterNodesByAttribs(direction, info, search_options)
				target_info = next(it)
				target_info.collapse()
				vbuf.updateCaret(target_info)
				vbuf.reportFocus()
				return

		except StopIteration:
			if direction == "next":
				ui.message(_("no next clickable element"))
			else:
				ui.message(_("no previous clickable element"))
		except Exception as e:
			log.error(f"ClickableNav: Jump failed: {e}", exc_info=True)
			ui.message(_("Jump failed"))
