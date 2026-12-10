/*
   Licensed to the Apache Software Foundation (ASF) under one or more
   contributor license agreements.  See the NOTICE file distributed with
   this work for additional information regarding copyright ownership.
   The ASF licenses this file to You under the Apache License, Version 2.0
   (the "License"); you may not use this file except in compliance with
   the License.  You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
*/
var showControllersOnly = false;
var seriesFilter = "";
var filtersOnlySampleSeries = true;

/*
 * Add header in statistics table to group metrics by category
 * format
 *
 */
function summaryTableHeader(header) {
    var newRow = header.insertRow(-1);
    newRow.className = "tablesorter-no-sort";
    var cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Requests";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 3;
    cell.innerHTML = "Executions";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 7;
    cell.innerHTML = "Response Times (ms)";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Throughput";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 2;
    cell.innerHTML = "Network (KB/sec)";
    newRow.appendChild(cell);
}

/*
 * Populates the table identified by id parameter with the specified data and
 * format
 *
 */
function createTable(table, info, formatter, defaultSorts, seriesIndex, headerCreator) {
    var tableRef = table[0];

    // Create header and populate it with data.titles array
    var header = tableRef.createTHead();

    // Call callback is available
    if(headerCreator) {
        headerCreator(header);
    }

    var newRow = header.insertRow(-1);
    for (var index = 0; index < info.titles.length; index++) {
        var cell = document.createElement('th');
        cell.innerHTML = info.titles[index];
        newRow.appendChild(cell);
    }

    var tBody;

    // Create overall body if defined
    if(info.overall){
        tBody = document.createElement('tbody');
        tBody.className = "tablesorter-no-sort";
        tableRef.appendChild(tBody);
        var newRow = tBody.insertRow(-1);
        var data = info.overall.data;
        for(var index=0;index < data.length; index++){
            var cell = newRow.insertCell(-1);
            cell.innerHTML = formatter ? formatter(index, data[index]): data[index];
        }
    }

    // Create regular body
    tBody = document.createElement('tbody');
    tableRef.appendChild(tBody);

    var regexp;
    if(seriesFilter) {
        regexp = new RegExp(seriesFilter, 'i');
    }
    // Populate body with data.items array
    for(var index=0; index < info.items.length; index++){
        var item = info.items[index];
        if((!regexp || filtersOnlySampleSeries && !info.supportsControllersDiscrimination || regexp.test(item.data[seriesIndex]))
                &&
                (!showControllersOnly || !info.supportsControllersDiscrimination || item.isController)){
            if(item.data.length > 0) {
                var newRow = tBody.insertRow(-1);
                for(var col=0; col < item.data.length; col++){
                    var cell = newRow.insertCell(-1);
                    cell.innerHTML = formatter ? formatter(col, item.data[col]) : item.data[col];
                }
            }
        }
    }

    // Add support of columns sort
    table.tablesorter({sortList : defaultSorts});
}

$(document).ready(function() {

    // Customize table sorter default options
    $.extend( $.tablesorter.defaults, {
        theme: 'blue',
        cssInfoBlock: "tablesorter-no-sort",
        widthFixed: true,
        widgets: ['zebra']
    });

    var data = {"OkPercent": 100.0, "KoPercent": 0.0};
    var dataset = [
        {
            "label" : "FAIL",
            "data" : data.KoPercent,
            "color" : "#FF6347"
        },
        {
            "label" : "PASS",
            "data" : data.OkPercent,
            "color" : "#9ACD32"
        }];
    $.plot($("#flot-requests-summary"), dataset, {
        series : {
            pie : {
                show : true,
                radius : 1,
                label : {
                    show : true,
                    radius : 3 / 4,
                    formatter : function(label, series) {
                        return '<div style="font-size:8pt;text-align:center;padding:2px;color:white;">'
                            + label
                            + '<br/>'
                            + Math.round10(series.percent, -2)
                            + '%</div>';
                    },
                    background : {
                        opacity : 0.5,
                        color : '#000'
                    }
                }
            }
        },
        legend : {
            show : true
        }
    });

    // Creates APDEX table
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.788659793814433, 500, 1500, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [0.25, 500, 1500, "06 - Documents Library"], "isController": true}, {"data": [0.75, 500, 1500, "POST /api/CompanyInformation/Authentication"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/Documents/getTopicForDocumentEdit"], "isController": false}, {"data": [1.0, 500, 1500, "POST /api/Documents/GetDocuments (keyword)"], "isController": false}, {"data": [0.75, 500, 1500, "02 - Session Token (JWT)"], "isController": true}, {"data": [1.0, 500, 1500, "12 - My Account"], "isController": true}, {"data": [0.0, 500, 1500, "01 - Login"], "isController": true}, {"data": [0.75, 500, 1500, "GET /api/Documents/GetLookupData/HideStatePlan"], "isController": false}, {"data": [1.0, 500, 1500, "09 - Document Updates"], "isController": true}, {"data": [1.0, 500, 1500, "POST /api/Documents/GetDocumentsUsedinPlan"], "isController": false}, {"data": [0.75, 500, 1500, "GET /api/UserMaster/GetUserMasterFindByParentUserId"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/Documents/UserPreference"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/Documents/GetLookupData/DocumentType"], "isController": false}, {"data": [1.0, 500, 1500, "15 - Logout"], "isController": true}, {"data": [1.0, 500, 1500, "POST /api/PlanDocument/GetPlanDocuments"], "isController": false}, {"data": [1.0, 500, 1500, "POST /api/UserMaster/AddLoginActivity"], "isController": false}, {"data": [0.5, 500, 1500, "05 - My Company / Custom Plans"], "isController": true}, {"data": [1.0, 500, 1500, "GET /api/UserMasterAdmin/GetEnterprisedetailsid"], "isController": false}, {"data": [1.0, 500, 1500, "POST /api/Documents/GetDocumentsLog"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/UserLocation/GetUserLocation"], "isController": false}, {"data": [0.75, 500, 1500, "GET /api/Plan/GetRecentPlanFindByUserID"], "isController": false}, {"data": [0.5, 500, 1500, "GET /api/HazardMaster/GetHazardMasterFindByUserID"], "isController": false}, {"data": [0.0, 500, 1500, "10 - Preferences"], "isController": true}, {"data": [1.0, 500, 1500, "GET /api/Plan/GetdecryptedID"], "isController": false}, {"data": [0.75, 500, 1500, "11 - Manage Reviewers / Approvers"], "isController": true}, {"data": [1.0, 500, 1500, "POST /api/Documents/GetDocuments"], "isController": false}, {"data": [0.25, 500, 1500, "07 - Document View / Manage"], "isController": true}, {"data": [1.0, 500, 1500, "Clear session variables"], "isController": false}, {"data": [0.5, 500, 1500, "14 - Search & Filter"], "isController": true}, {"data": [0.5, 500, 1500, "Resolve scenario, threads, ramp-up, duration"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/UserMaster/CheckIsAssosiateUser"], "isController": false}, {"data": [0.5, 500, 1500, "03 - Session Bootstrap"], "isController": true}, {"data": [1.0, 500, 1500, "POST /api/Documents/GetDocumentFilterCombinedString"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/PlanDocument/GetPlanDocumentStatisticsCount"], "isController": false}, {"data": [0.75, 500, 1500, "GET /api/InductryMaster/GetInductryMaster"], "isController": false}, {"data": [1.0, 500, 1500, "POST /api/PlanDocument/GetDocuments"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/Plan/GetUniqueMetadataClientType"], "isController": false}, {"data": [0.5, 500, 1500, "GET /api/Documents/GetUserDocumentFindByUserDocumentId"], "isController": false}, {"data": [0.0, 500, 1500, "POST /api/BLRAuth/GetBLRAuth"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/UserMasterAdmin/AddUserLogoutHistory"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/Plan/GetPlanFindByID"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/UserMaster/GetUserMasterFindByUserID"], "isController": false}, {"data": [1.0, 500, 1500, "POST /api/Plan/GetPlanWithPages (keyword)"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/CompanyInformation/GetCompanyInformationFindByUserId"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/UserDocument/GetRecentDocumentUpdateFindByUserID"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/Plan/GetDocumentUpdateList"], "isController": false}, {"data": [0.5, 500, 1500, "04 - Dashboard"], "isController": true}, {"data": [1.0, 500, 1500, "Log run summary"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/QuestionMaster/GetQuestionMaster"], "isController": false}, {"data": [0.75, 500, 1500, "POST /api/UserMaster/GetUserMasterFindByBLRUserID"], "isController": false}, {"data": [1.0, 500, 1500, "POST /api/Plan/GetPlanWithPages"], "isController": false}, {"data": [0.75, 500, 1500, "POST /api/UserMaster/AddUserSubscriptionDetails"], "isController": false}, {"data": [0.75, 500, 1500, "GET /api/Documents/GetClientSideTypeWithBothOption"], "isController": false}, {"data": [1.0, 500, 1500, "GET /api/PlanLocation/GetPlanLocation"], "isController": false}, {"data": [0.5, 500, 1500, "13 - Plan Detail & Plan Documents"], "isController": true}]}, function(index, item){
        switch(index){
            case 0:
                item = item.toFixed(3);
                break;
            case 1:
            case 2:
                item = formatDuration(item);
                break;
        }
        return item;
    }, [[0, 0]], 3);

    // Create statistics table
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 72, 0, 0.0, 407.8055555555556, 8, 2705, 226.5, 847.6000000000001, 1183.9499999999987, 2705.0, 1.1964902951342729, 15.781068890629154, 0.9900807890604227], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["06 - Documents Library", 2, 0, 0.0, 2067.5, 1203, 2932, 2067.5, 2932.0, 2932.0, 2932.0, 0.05550775720906997, 0.7643157975077017, 0.2515195248535983], "isController": true}, {"data": ["POST /api/CompanyInformation/Authentication", 2, 0, 0.0, 358.5, 213, 504, 358.5, 504.0, 504.0, 504.0, 0.06152331733727083, 0.050107858065706896, 0.041606344976621135], "isController": false}, {"data": ["GET /api/Documents/getTopicForDocumentEdit", 2, 0, 0.0, 226.5, 213, 240, 226.5, 240.0, 240.0, 240.0, 0.058601189604148965, 3.697883856104779, 0.04761346655337104], "isController": false}, {"data": ["POST /api/Documents/GetDocuments (keyword)", 1, 0, 0.0, 411.0, 411, 411, 411.0, 411.0, 411.0, 411.0, 2.4330900243309004, 25.333599452554747, 2.9534481447688568], "isController": false}, {"data": ["02 - Session Token (JWT)", 2, 0, 0.0, 358.5, 213, 504, 358.5, 504.0, 504.0, 504.0, 0.06152710268873438, 0.050110941057035625, 0.04160890489448102], "isController": true}, {"data": ["12 - My Account", 2, 0, 0.0, 208.0, 207, 209, 208.0, 209.0, 209.0, 209.0, 0.05804167392187591, 0.10100611614138952, 0.04693213477276685], "isController": true}, {"data": ["01 - Login", 2, 0, 0.0, 3125.5, 2931, 3320, 3125.5, 3320.0, 3320.0, 3320.0, 0.05748447919061853, 0.2648271783024833, 0.0595615550988733], "isController": true}, {"data": ["GET /api/Documents/GetLookupData/HideStatePlan", 2, 0, 0.0, 465.5, 207, 724, 465.5, 724.0, 724.0, 724.0, 0.06015037593984962, 0.07148731203007519, 0.048402255639097745], "isController": false}, {"data": ["09 - Document Updates", 2, 0, 0.0, 387.5, 349, 426, 387.5, 426.0, 426.0, 426.0, 0.05860977611065526, 0.140858065437815, 0.04870792917008557], "isController": true}, {"data": ["POST /api/Documents/GetDocumentsUsedinPlan", 2, 0, 0.0, 243.0, 234, 252, 243.0, 252.0, 252.0, 252.0, 0.058447061573979366, 0.01980579137321371, 0.057590903445454276], "isController": false}, {"data": ["GET /api/UserMaster/GetUserMasterFindByParentUserId", 2, 0, 0.0, 779.5, 221, 1338, 779.5, 1338.0, 1338.0, 1338.0, 0.056151384131618846, 0.6433829980627772, 0.04721322435285529], "isController": false}, {"data": ["GET /api/Documents/UserPreference", 2, 0, 0.0, 209.0, 209, 209, 209.0, 209.0, 209.0, 209.0, 0.05894314933246884, 0.11138183003742891, 0.04685519878577113], "isController": false}, {"data": ["GET /api/Documents/GetLookupData/DocumentType", 2, 0, 0.0, 289.5, 211, 368, 289.5, 368.0, 368.0, 368.0, 0.05960896518836433, 0.0683989590784454, 0.04790837729494516], "isController": false}, {"data": ["15 - Logout", 1, 0, 0.0, 228.0, 228, 228, 228.0, 228.0, 228.0, 228.0, 4.385964912280701, 1.4776932565789473, 3.7520559210526314], "isController": true}, {"data": ["POST /api/PlanDocument/GetPlanDocuments", 1, 0, 0.0, 251.0, 251, 251, 251.0, 251.0, 251.0, 251.0, 3.9840637450199203, 5.40027390438247, 4.7855453187251], "isController": false}, {"data": ["POST /api/UserMaster/AddLoginActivity", 2, 0, 0.0, 236.5, 205, 268, 236.5, 268.0, 268.0, 268.0, 0.06092174601724085, 0.01987096012671723, 0.06080275823205093], "isController": false}, {"data": ["05 - My Company / Custom Plans", 2, 0, 0.0, 655.0, 636, 674, 655.0, 674.0, 674.0, 674.0, 0.06053451980992161, 0.6621554261630195, 0.17953450845969915], "isController": true}, {"data": ["GET /api/UserMasterAdmin/GetEnterprisedetailsid", 2, 0, 0.0, 208.0, 207, 209, 208.0, 209.0, 209.0, 209.0, 0.05804335838871637, 0.10100904750848884, 0.04693349682212613], "isController": false}, {"data": ["POST /api/Documents/GetDocumentsLog", 2, 0, 0.0, 272.5, 225, 320, 272.5, 320.0, 320.0, 320.0, 0.05727868946358507, 0.037365395079760576, 0.055488730417848034], "isController": false}, {"data": ["GET /api/UserLocation/GetUserLocation", 2, 0, 0.0, 210.0, 210, 210, 210.0, 210.0, 210.0, 210.0, 0.05867683731846853, 0.3277651459586328, 0.04721651752970515], "isController": false}, {"data": ["GET /api/Plan/GetRecentPlanFindByUserID", 2, 0, 0.0, 488.0, 229, 747, 488.0, 747.0, 747.0, 747.0, 0.05990176111177669, 2.4388323462022283, 0.04831919402180424], "isController": false}, {"data": ["GET /api/HazardMaster/GetHazardMasterFindByUserID", 2, 0, 0.0, 840.0, 821, 859, 840.0, 859.0, 859.0, 859.0, 0.055374051719364305, 4.68051335206822, 0.0449914170219835], "isController": false}, {"data": ["10 - Preferences", 2, 0, 0.0, 2146.5, 1721, 2572, 2146.5, 2572.0, 2572.0, 2572.0, 0.054084750804510674, 5.59999002812407, 0.21929676302766435], "isController": true}, {"data": ["GET /api/Plan/GetdecryptedID", 2, 0, 0.0, 206.0, 206, 206, 206.0, 206.0, 206.0, 206.0, 0.05810237638719424, 0.01889462044622625, 0.04624359058160479], "isController": false}, {"data": ["11 - Manage Reviewers / Approvers", 2, 0, 0.0, 779.5, 221, 1338, 779.5, 1338.0, 1338.0, 1338.0, 0.056151384131618846, 0.6433829980627772, 0.04721322435285529], "isController": true}, {"data": ["POST /api/Documents/GetDocuments", 2, 0, 0.0, 374.0, 361, 387, 374.0, 387.0, 387.0, 387.0, 0.056832712909550734, 0.5745987077661902, 0.06893186468131056], "isController": false}, {"data": ["07 - Document View / Manage", 2, 0, 0.0, 1677.5, 1388, 1967, 1677.5, 1967.0, 1967.0, 1967.0, 0.05578489345085351, 14.615533129253599, 0.24471263806761132], "isController": true}, {"data": ["Clear session variables", 1, 0, 0.0, 10.0, 10, 10, 10.0, 10.0, 10.0, 10.0, 100.0, 0.48828125, 0.0], "isController": false}, {"data": ["14 - Search & Filter", 1, 0, 0.0, 621.0, 621, 621, 621.0, 621.0, 621.0, 621.0, 1.6103059581320451, 24.091686795491142, 4.1437072262479875], "isController": true}, {"data": ["Resolve scenario, threads, ramp-up, duration", 1, 0, 0.0, 547.0, 547, 547, 547.0, 547.0, 547.0, 547.0, 1.8281535648994516, 0.0, 0.0], "isController": false}, {"data": ["GET /api/UserMaster/CheckIsAssosiateUser", 2, 0, 0.0, 222.5, 206, 239, 222.5, 239.0, 239.0, 239.0, 0.06125574272588055, 0.020338820826952528, 0.04953101071975498], "isController": false}, {"data": ["03 - Session Bootstrap", 2, 0, 0.0, 814.0, 630, 998, 814.0, 998.0, 998.0, 998.0, 0.05981040102873889, 0.14459047631508118, 0.16062363557522652], "isController": true}, {"data": ["POST /api/Documents/GetDocumentFilterCombinedString", 2, 0, 0.0, 300.0, 211, 389, 300.0, 389.0, 389.0, 389.0, 0.05730659025787966, 0.022609240687679083, 0.05092675501432665], "isController": false}, {"data": ["GET /api/PlanDocument/GetPlanDocumentStatisticsCount", 2, 0, 0.0, 223.5, 223, 224, 223.5, 224.0, 224.0, 224.0, 0.060485090425210185, 0.02268190890945382, 0.049557608268311855], "isController": false}, {"data": ["GET /api/InductryMaster/GetInductryMaster", 2, 0, 0.0, 655.0, 209, 1101, 655.0, 1101.0, 1101.0, 1101.0, 0.057025547445255474, 0.20671760948905107, 0.045609300153968975], "isController": false}, {"data": ["POST /api/PlanDocument/GetDocuments", 1, 0, 0.0, 411.0, 411, 411, 411.0, 411.0, 411.0, 411.0, 2.4330900243309004, 24.39267791970803, 2.970080596107056], "isController": false}, {"data": ["GET /api/Plan/GetUniqueMetadataClientType", 2, 0, 0.0, 206.5, 205, 208, 206.5, 208.0, 208.0, 208.0, 0.06128201985537444, 0.027588878079421494, 0.04901364673979654], "isController": false}, {"data": ["GET /api/Documents/GetUserDocumentFindByUserDocumentId", 2, 0, 0.0, 726.5, 507, 946, 726.5, 946.0, 946.0, 946.0, 0.0576734529096257, 11.304841596256994, 0.047591862996712614], "isController": false}, {"data": ["POST /api/BLRAuth/GetBLRAuth", 2, 0, 0.0, 2669.0, 2633, 2705, 2669.0, 2705.0, 2705.0, 2705.0, 0.05899705014749263, 0.11090754056047199, 0.025062223451327435], "isController": false}, {"data": ["GET /api/UserMasterAdmin/AddUserLogoutHistory", 1, 0, 0.0, 218.0, 218, 218, 218.0, 218.0, 218.0, 218.0, 4.587155963302752, 1.523079128440367, 3.9241685779816513], "isController": false}, {"data": ["GET /api/Plan/GetPlanFindByID", 1, 0, 0.0, 208.0, 208, 208, 208.0, 208.0, 208.0, 208.0, 4.807692307692308, 3.7794846754807696, 3.8123497596153846], "isController": false}, {"data": ["GET /api/UserMaster/GetUserMasterFindByUserID", 2, 0, 0.0, 209.0, 207, 211, 209.0, 211.0, 211.0, 211.0, 0.060571186286683426, 0.10691642501287138, 0.04885917956328175], "isController": false}, {"data": ["POST /api/Plan/GetPlanWithPages (keyword)", 1, 0, 0.0, 210.0, 210, 210, 210.0, 210.0, 210.0, 210.0, 4.761904761904763, 21.66108630952381, 6.473214285714286], "isController": false}, {"data": ["GET /api/CompanyInformation/GetCompanyInformationFindByUserId", 2, 0, 0.0, 207.0, 207, 207, 207.0, 207.0, 207.0, 207.0, 0.05918385464445299, 0.037047705885834344, 0.048664849229130294], "isController": false}, {"data": ["GET /api/UserDocument/GetRecentDocumentUpdateFindByUserID", 2, 0, 0.0, 299.5, 297, 302, 299.5, 302.0, 302.0, 302.0, 0.06022282445046673, 0.2038989573923517, 0.049636781090033125], "isController": false}, {"data": ["GET /api/Plan/GetDocumentUpdateList", 2, 0, 0.0, 387.5, 349, 426, 387.5, 426.0, 426.0, 426.0, 0.058606341206118504, 0.14084981026197035, 0.04870507457656919], "isController": false}, {"data": ["04 - Dashboard", 2, 0, 0.0, 1011.0, 755, 1267, 1011.0, 1267.0, 1267.0, 1267.0, 0.05898139137102244, 2.623174341620219, 0.14451592866200713], "isController": true}, {"data": ["Log run summary", 1, 0, 0.0, 8.0, 8, 8, 8.0, 8.0, 8.0, 8.0, 125.0, 0.0, 0.0], "isController": false}, {"data": ["GET /api/QuestionMaster/GetQuestionMaster", 2, 0, 0.0, 234.5, 233, 236, 234.5, 236.0, 236.0, 236.0, 0.05921364282330649, 0.5435049110315016, 0.048284562263145425], "isController": false}, {"data": ["POST /api/UserMaster/GetUserMasterFindByBLRUserID", 2, 0, 0.0, 456.5, 226, 687, 456.5, 687.0, 687.0, 687.0, 0.06232859636000997, 0.1699732473977811, 0.03810322394664672], "isController": false}, {"data": ["POST /api/Plan/GetPlanWithPages", 2, 0, 0.0, 226.0, 225, 227, 226.0, 227.0, 227.0, 227.0, 0.06136286932776976, 0.6232166416101617, 0.08329530113828122], "isController": false}, {"data": ["POST /api/UserMaster/AddUserSubscriptionDetails", 2, 0, 0.0, 368.5, 214, 523, 368.5, 523.0, 523.0, 523.0, 0.06041018515721751, 0.019704103361826805, 0.05321287794122089], "isController": false}, {"data": ["GET /api/Documents/GetClientSideTypeWithBothOption", 2, 0, 0.0, 638.5, 213, 1064, 638.5, 1064.0, 1064.0, 1064.0, 0.05801641864647695, 0.053880482551562095, 0.047648250079772574], "isController": false}, {"data": ["GET /api/PlanLocation/GetPlanLocation", 1, 0, 0.0, 215.0, 215, 215, 215.0, 215.0, 215.0, 215.0, 4.651162790697675, 24.196039244186046, 3.7654433139534884], "isController": false}, {"data": ["13 - Plan Detail & Plan Documents", 1, 0, 0.0, 1291.0, 1291, 1291, 1291.0, 1291.0, 1291.0, 1291.0, 0.774593338497289, 13.705914746320682, 3.7337819519752133], "isController": true}]}, function(index, item){
        switch(index){
            // Errors pct
            case 3:
                item = item.toFixed(2) + '%';
                break;
            // Mean
            case 4:
            // Mean
            case 7:
            // Median
            case 8:
            // Percentile 1
            case 9:
            // Percentile 2
            case 10:
            // Percentile 3
            case 11:
            // Throughput
            case 12:
            // Kbytes/s
            case 13:
            // Sent Kbytes/s
                item = item.toFixed(2);
                break;
        }
        return item;
    }, [[0, 0]], 0, summaryTableHeader);

    // Create error table
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": []}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 72, 0, "", "", "", "", "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
