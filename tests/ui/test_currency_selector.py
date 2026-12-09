from src.application.dtos import FreshnessKind, RatesRefreshOutcomeDTO, SourceStatus


def test_selector_searches_currency_by_code_and_russian_name(
    main_window,
    snapshot,
) -> None:
    main_window._vm.apply_refresh_outcome(
        RatesRefreshOutcomeDTO(
            status=SourceStatus.READY,
            freshness=FreshnessKind.CURRENT,
            snapshot=snapshot,
            is_online=True,
        )
    )
    popup = main_window._source_selector.popup
    popup.set_options(main_window._vm.currency_options, "EUR")

    popup.filter_text("usd")
    assert popup.visible_codes() == ["USD"]
    popup.filter_text("румын")
    assert popup.visible_codes() == ["RON"]

    popup.filter_text("not found")
    assert popup.visible_codes() == []
    assert not popup._empty_label.isHidden()


def test_selecting_currency_updates_view_model_and_result_currency(
    main_window,
    snapshot,
) -> None:
    main_window._vm.apply_refresh_outcome(
        RatesRefreshOutcomeDTO(
            status=SourceStatus.READY,
            freshness=FreshnessKind.CURRENT,
            snapshot=snapshot,
            is_online=True,
        )
    )
    selector = main_window._source_selector
    selector.popup.set_options(main_window._vm.currency_options, "EUR")
    selector.popup.filter_text("USD")
    item = selector.popup._list_widget.item(0)

    selector.popup._on_item_clicked(item)

    assert selector.selected_code == "USD"
    assert main_window._vm.source_code == "USD"
    assert main_window._convert_button.isEnabled()


def test_swap_control_is_enabled_after_currency_options_load(
    main_window,
    snapshot,
) -> None:
    main_window._vm.apply_refresh_outcome(
        RatesRefreshOutcomeDTO(
            status=SourceStatus.READY,
            freshness=FreshnessKind.CURRENT,
            snapshot=snapshot,
            is_online=True,
        )
    )
    assert main_window._swap_button.isEnabled()
    assert main_window._source_selector.selected_code == "EUR"
    assert main_window._target_selector.selected_code == "MDL"
